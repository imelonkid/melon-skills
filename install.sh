#!/usr/bin/env bash
# macOS 的建项基线跟踪公共 main；其余 skills 统一软链到开发工作区，覆盖 Claude、Codex 与 Antigravity。
set -euo pipefail
R="$(cd "$(dirname "$0")" && pwd)"
STAMP="$(date +%Y%m%d-%H%M%S)"
if [[ "$OSTYPE" == darwin* ]]; then
  /usr/bin/python3 "$R/scripts/install_project_init.py"
fi

AGENT_ROOTS=(
  "$HOME/.claude"
  "$HOME/.codex"
  "$HOME/.gemini/config"
)

for root in "${AGENT_ROOTS[@]}"; do
  D="$root/skills"
  BK="$root/skills-backup/$STAMP"
  label="${root#"$HOME/"}"
  mkdir -p "$D"
  for s in "$R"/skills/*/; do
    s="${s%/}"; n="$(basename "$s")"; dst="$D/$n"
    if [[ "$n" == project-init && "$OSTYPE" == darwin* ]]; then continue; fi
    [[ -f "$s/SKILL.md" ]] || { echo "  ? 跳过 ${label}/${n}（没有 SKILL.md）"; continue; }
    if [[ -L "$dst" && "$(readlink "$dst")" == "$s" ]]; then echo "  = ${label}/${n}"; continue; fi
    if [[ -e "$dst" || -L "$dst" ]]; then mkdir -p "$BK"; mv "$dst" "$BK/"; echo "  ↪ 备份 $dst → $BK/"; fi
    ln -s "$s" "$dst"; echo "  + ${label}/${n} → $s"
  done
done

# 提交前敏感信息扫描（仓库是公开的）
git -C "$R" config core.hooksPath .githooks && echo "  ✓ pre-commit 敏感信息扫描已启用"
