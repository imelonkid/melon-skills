#!/usr/bin/env bash
# 在持有人自己的终端核对签名与公证材料；只读，不输出或保存解密后的私钥。
#
#   verify-materials.sh [<p12路径> <p8路径>]
#
# 参数留空时自动读取本地环境变量 MAC_CERT_P12 / MAC_CERT_P8（若未导出且
# ~/.zsh/conf.d/apple.zsh 可读，则先加载它）；若已提供 MAC_CERT_P12_PASSWORD
# 则直接用于校验，否则在交互终端隐藏提示输入。
# 自动兼容 OpenSSL 3（macOS 钥匙串导出的 RC2-40-CBC .p12 需 -legacy）与
# macOS 自带 LibreSSL（pkey 不支持 -check，改用 pkey -pubout 校验证书私钥可解析）。
set -euo pipefail

apple_conf="${APPLE_ENV_FILE:-$HOME/.zsh/conf.d/apple.zsh}"
if [[ -z "${MAC_CERT_P12:-}" || -z "${MAC_CERT_P8:-}" || -z "${MAC_CERT_P12_PASSWORD:-}" ]]; then
  if [[ -r "$apple_conf" ]]; then
    # shellcheck disable=SC1090
    source "$apple_conf"
  fi
fi

p12="${1:-${MAC_CERT_P12:-}}"
p8="${2:-${MAC_CERT_P8:-}}"
[[ -n "$p12" ]] || { echo "缺少签名 p12 路径：请传入第 1 个参数或设置环境变量 MAC_CERT_P12" >&2; exit 2; }
[[ -n "$p8" ]] || { echo "缺少公证 p8 路径：请传入第 2 个参数或设置环境变量 MAC_CERT_P8" >&2; exit 2; }
[[ -f "$p12" ]] || { echo "签名 p12 文件不存在：$p12" >&2; exit 2; }
[[ -f "$p8" ]] || { echo "公证 p8 文件不存在：$p8" >&2; exit 2; }

if [[ -n "${MAC_CERT_P12_PASSWORD:-}" ]]; then
  pass="$MAC_CERT_P12_PASSWORD"
else
  [[ -t 0 ]] || { echo "请在本机交互终端运行，或通过环境变量 MAC_CERT_P12_PASSWORD 提供 p12 密码" >&2; exit 2; }
  read -rs -p "p12 导出密码：" pass
  echo >&2
fi

pkcs12_cmd=(pkcs12)
if openssl pkcs12 -help 2>&1 | grep -q -- '-legacy'; then
  pkcs12_cmd+=(-legacy)
fi

cert() { printf '%s\n' "$pass" | openssl "${pkcs12_cmd[@]}" -in "$p12" -clcerts -nokeys -passin stdin; }
cert | openssl x509 -checkend 0 -noout
subject=$(cert | openssl x509 -noout -subject)
[[ "$subject" == *"Developer ID Application:"* ]] || { echo "需要 Developer ID Application 证书" >&2; exit 1; }
certkey=$(cert | openssl x509 -pubkey -noout)
privkey=$(printf '%s\n' "$pass" | openssl "${pkcs12_cmd[@]}" -in "$p12" -nocerts -nodes -passin stdin | openssl pkey -pubout)
[[ "$certkey" == "$privkey" ]] || { echo "p12 中证书与签名私钥不匹配" >&2; exit 1; }

if openssl pkey -help 2>&1 | grep -q -- '-check'; then
  openssl pkey -in "$p8" -noout -check >/dev/null
else
  openssl pkey -in "$p8" -pubout >/dev/null
fi

echo "通过：Developer ID Application 证书有效，含配对私钥，公证私钥可解析。"
