#!/usr/bin/env bash
# 从本机环境变量（默认兼容 ~/.zsh/conf.d/apple.zsh）读取 Apple 签名与公证材料，
# 写入指定 GitHub 仓库的 production（或 --env 指定）环境 Secrets。
#
# ⚠️ 本脚本传入 --apply 时会改写 GitHub 仓库 Secrets；默认只读预检（不写入）。
#
#   sync-apple-secrets.sh --repo <owner/repo> [--env production] [--skip-verify] [--apply]
#
# 依赖本机环境变量（均不输出到终端，全部经 stdin 写入 gh secret set）：
#   MAC_CERT_P12             Developer ID Application .p12 文件路径
#   MAC_CERT_P12_PASSWORD    .p12 导出密码
#   MAC_CERT_P8              Apple 公证 .p8 文件路径
#   NOTARY_KEY_ID            App Store Connect API Key ID
#   NOTARY_ISSUER_ID         App Store Connect Issuer ID
set -euo pipefail

REPO=""
ENV_NAME="production"
APPLY=0
SKIP_VERIFY=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --repo|-R) REPO="${2:?--repo 需要 owner/repo}"; shift 2 ;;
    --env) ENV_NAME="${2:?--env 需要环境名}"; shift 2 ;;
    --apply) APPLY=1; shift ;;
    --skip-verify) SKIP_VERIFY=1; shift ;;
    -h|--help) sed -n '2,16p' "$0"; exit 0 ;;
    *) echo "不认识的参数：$1" >&2; exit 2 ;;
  esac
done

[[ -n "$REPO" ]] || { echo "用法：sync-apple-secrets.sh --repo <owner/repo> [--env production] [--apply]" >&2; exit 2; }

apple_conf="${APPLE_ENV_FILE:-$HOME/.zsh/conf.d/apple.zsh}"
if [[ -z "${MAC_CERT_P12:-}" || -z "${MAC_CERT_P8:-}" || -z "${MAC_CERT_P12_PASSWORD:-}" || -z "${NOTARY_KEY_ID:-}" || -z "${NOTARY_ISSUER_ID:-}" ]]; then
  if [[ -r "$apple_conf" ]]; then
    # shellcheck disable=SC1090
    source "$apple_conf"
  fi
fi

missing=()
for var in MAC_CERT_P12 MAC_CERT_P12_PASSWORD MAC_CERT_P8 NOTARY_KEY_ID NOTARY_ISSUER_ID; do
  [[ -n "${!var:-}" ]] || missing+=("$var")
done
if (( ${#missing[@]} > 0 )); then
  echo "✗ 缺少本地环境变量：${missing[*]}（请检查 ${apple_conf}）" >&2
  exit 1
fi
[[ -f "$MAC_CERT_P12" ]] || { echo "✗ MAC_CERT_P12 指向的文件不存在" >&2; exit 1; }
[[ -f "$MAC_CERT_P8" ]] || { echo "✗ MAC_CERT_P8 指向的文件不存在" >&2; exit 1; }

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
if (( ! SKIP_VERIFY )); then
  bash "$SCRIPT_DIR/verify-materials.sh" "$MAC_CERT_P12" "$MAC_CERT_P8"
fi

SECRETS=(
  MACOS_CERT_P12_BASE64
  MACOS_CERT_P12_PASSWORD
  NOTARY_KEY_P8_BASE64
  NOTARY_KEY_ID
  NOTARY_ISSUER_ID
)

if (( ! APPLY )); then
  echo "▸ 预检通过（只读模式，未写入 GitHub）：目标 ${REPO} / 环境 ${ENV_NAME}"
  echo "  将写入的 Secrets：${SECRETS[*]}"
  echo "  确认写入请追加 --apply"
  exit 0
fi

echo "▸ 写入 Apple 签名与公证 Secrets 到 ${REPO}（环境：${ENV_NAME}）"
base64 -i "$MAC_CERT_P12" | tr -d '\r\n' | gh secret set MACOS_CERT_P12_BASE64 --env "$ENV_NAME" -R "$REPO"
printf '%s' "$MAC_CERT_P12_PASSWORD" | gh secret set MACOS_CERT_P12_PASSWORD --env "$ENV_NAME" -R "$REPO"
base64 -i "$MAC_CERT_P8" | tr -d '\r\n' | gh secret set NOTARY_KEY_P8_BASE64 --env "$ENV_NAME" -R "$REPO"
printf '%s' "$NOTARY_KEY_ID" | gh secret set NOTARY_KEY_ID --env "$ENV_NAME" -R "$REPO"
printf '%s' "$NOTARY_ISSUER_ID" | gh secret set NOTARY_ISSUER_ID --env "$ENV_NAME" -R "$REPO"
echo "✓ 已完成 5 项 Apple 签名与公证 Secret 写入：${REPO}（${ENV_NAME}）"
