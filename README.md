# melon-skills

Claude Code、Codex 和 Antigravity 共用的研发与运维技能。

| Skill | 用途 |
|---|---|
| [`project-init`](skills/project-init/SKILL.md) | 按 melon-ops 运维规范与**项目基线**（`templates/BASELINE.md`）初始化新项目（或纳管已有项目）：GitHub 托管、自动定级（数据 / 灾备 / 主备裁判）、部署与可观测模板、CLAUDE.md 边界（强制）、服务注册、Hero 端登记与内网制品交付、上线准入检查 |
| [`hero-pages`](skills/hero-pages/SKILL.md) | 维护与接入统一托管在 `imelonkid/melon-pages` 的产品 Hero 宣传页：多站静态目录与 `sites.yaml` 登记、零进程边缘路由、30 天资源版本化、三端响应式与下载链接校验 QA、PR 与门户发版规范 |
| [`aliyun-oss-tools`](skills/aliyun-oss-tools/SKILL.md) | 阿里云 OSS 工具：创建最小权限 RAM 子账号与写策略、配置 Bucket 匿名只读、静态核对策略 JSON、实测目标前缀 PUT 写入与匿名 GET 回读、排查 403 与检查 GitHub 环境 |
| [`macos-desktop-launch`](skills/macos-desktop-launch/SKILL.md) | 通过门户发布 macOS 桌面 App，复用 `aliyun-oss-tools` 验证 OSS 读写，核对 Developer ID 签名、公证、版本清单和最终安装包 |
| [`server-ops`](skills/server-ops/SKILL.md) | 多云服务器运维：巡检、排障、部署、基线收敛、灾备。坐标来自环境变量，事实在私有仓库 |
| [`article-review`](skills/article-review/SKILL.md) | 博客文章发布前审阅：错别字、语病、文笔、标签、图片；产出待审 commit 与逐字 diff |
| [`antigravity-delegate`](skills/antigravity-delegate/SKILL.md) | 通过本机已登录的 `agy` 做单次只读审查，或先按需求规模分流，简单任务直接处理，大型开发用 Swarm 分工。Codex 与 AGY 交叉审查。支持按会话 ID 追问。 |

在 Codex 中可以说「让 Antigravity 只读复核本次改动」，也可以说「按委派流程开发，先出方案，验收通过后提 PR，不合并」。显式调用时，在 `$` 菜单里选择 `melon-skills:antigravity-delegate`（仓库软链）或 `antigravity-delegate`（单独复制）。[查看委派示例](site/antigravity-delegate.html)

> AI 视觉与多媒体创作类技能（如 `ai-video-studio` 等）已独立拆分至公开仓库 [imelonkid/melon-art-skills](https://github.com/imelonkid/melon-art-skills)，本仓库聚焦研发基线、运维与发布工程技能。

图文介绍：用浏览器打开仓库根目录的 [`index.html`](index.html)，顶部菜单可跳到每个 skill 的介绍页。

## 安装

### 方式一：本地开发工作区软链（主力运维机推荐，实时同步）

```bash
git clone git@github.com:imelonkid/melon-skills.git ~/Workspace/melon-skills
~/Workspace/melon-skills/install.sh
```

在 macOS 上，Claude（`~/.claude`）、Codex（`~/.codex`）与 Antigravity（`~/.gemini/config`）的 `project-init` 都链接到独立的 `~/.local/share/melon-skills/main/skills/project-init`。CI 每次运行会读取本仓库的默认分支 `main`。本机登录时和每 15 分钟由用户 LaunchAgent 快进更新同一分支，离线时可继续用上次成功取到的版本。仅安装建项基线可运行 `/usr/bin/python3 scripts/install_project_init.py`。更新失败时查看 `~/Library/Logs/cn.melonkid.project-init-sync.log`。

已有入口各自备份到对应目录的 `skills-backup/` 时间目录（保留非本仓库自带的 skill）。开发基线请编辑工作区并提交 PR。业务仓库的 `.melon-baseline` 在项目完成适配后更新。

完整安装还会把其余 skills 统一软链到 Claude、Codex 与 Antigravity 的技能目录，并启用提交前的敏感信息扫描。其他系统沿用工作区软链。

### 方式二：多平台插件 / CLI 一键安装（一份 `skills/`，六端通用）

本仓库根目录已提供多平台声明式清单，可直接按目标工具一键安装：

```bash
# Antigravity
agy plugin install https://github.com/imelonkid/melon-skills

# Claude Code（在对话中执行）
/plugin marketplace add imelonkid/melon-skills
/plugin install melon-skills@melon-skills

# Cursor（在编辑器命令中执行）
/add-plugin imelonkid/melon-skills

# OpenAI Codex
codex plugin marketplace add https://github.com/imelonkid/melon-skills
codex plugin add melon-skills@melon-skills

# Vercel skills CLI / Context7 CLI
npx skills add imelonkid/melon-skills --list
npx ctx7 skills install /imelonkid/melon-skills
```

## 规则

这是**公开仓库**，维护规范见 [`AGENTS.md`](AGENTS.md)。要点：

- **零敏感信息**：IP、端口、面板入口、部署路径、密钥、token、手机号、证件一律不进仓库。依赖的数据走环境变量（定义在私有仓库 `melon-ops` 的 `ops.zsh`），skill 只写变量名。
- **提交前自动扫描**：`scripts/scan-secrets.sh`，连同本机环境变量的实际值一起比对。
- **改代码同步改文档**：`SKILL.md`、本 README、`site/site.js`、`site/<skill>.html`、`index.html`。

## License

MIT
