# 项目基线 v6

> v6 2026-11-24（业务运行配置接入配置中心）· v5 2026-11-11（macOS 发行校验移到 tag 阶段）· v4 2026-11-06（新增注册驱动的 Hero 发布方式；存量静态页按需迁移）· v3 2026-10-21（新增「技术架构与选型」）· v2 2026-10-14· 规范（要求）在运维仓库 `docs/01-standard.md`；**项目基线是规范在项目里的落地**：一份新项目照着就能满足规范的文件集合与约定。所有项目都对照本基线，**不以任何具体业务项目为样板**。
>
> 项目根目录的 `.melon-baseline` 记录它按哪一版接入；`scripts/check.sh` 按本文逐项检查并报告。

## 按项目类型

| 项 | 服务 | 静态站 | 库或工具 | 规范 |
|---|---|---|---|---|
| git + GitHub（默认私有，`main`，提交信息 `<类型>(<范围>): <中文>`）；**PR 一律以 `main` 为目标**，不开叠加 PR（PR 的目标是另一个 PR 的分支：前一个合并后后一个会落空或冲突）；**PR 合并或关闭后分支作废**，后续改动从最新 main 开新分支（往已合并的分支再推，提交进不了 main，也不会有新 PR；门户「待处理」会列出这种分支） | ✓ | ✓ | ✓ | §5.1 |
| `.gitignore`（`templates/gitignore`）：`.env`、`data/`、数据库、私钥不进 git | ✓ | ✓ | ✓ | §5.4、§5.5 |
| `README.md`（`templates/README.md`，含上线准入、GitHub production 环境清单）。**公开仓库的 README 面向用户**，只写产品本身：上线准入、GitHub production 环境、技术选型例外、发布与回滚这些运维内容放 `docs/MAINTAINING.md`，README 不引用它（`check.sh` 两处都认） | ✓ | ✓ | ✓ | — |
| `CLAUDE.md`（`templates/CLAUDE.md`）且有「边界（强制）」 | ✓ | ✓ | ✓ | — |
| `.melon-baseline`（`templates/melon-baseline`） | ✓ | ✓ | ✓ | — |
| `deploy/Dockerfile`（`stacks/<栈>/Dockerfile`；Node 服务 `stacks/nestjs/`）：钉版本、`APP_VERSION` 烘进镜像 | ✓ | ✓ | | §5.1 |
| `deploy/docker-compose.prod.yml`（`templates/docker-compose.prod.yml`）：`mem_limit` / `healthcheck` / `restart`、只绑 127.0.0.1、`env_file: .env`、数据只在 `./data` | ✓ | ✓ | | §5.5、§5.6、§6.5 |
| 普通运行配置由 r-nacos 维护，在私有运维注册表记录 `deploy.config_center` 的配置位置、交付方式及生效时机，首次发布验证应用实际取值 | 有普通运行配置时 | | | §5.4、§9.2 |
| `.env.example`（`templates/env.example`） | ✓ | 有配置才要 | | §5.4 |
| 健康检查 `GET /health` → `{"ok", "version"}`，`version` = 本次 tag（`stacks/nestjs/src/health/`、`stacks/python/health.py`；静态站在 Caddyfile）。**发布流水线用它验收**：门户 `server-release` 的最后一步探 `/health`，版本 = 本次 tag 且健康、稳定 20 秒才算上线完成 | ✓ | ✓ | | §8、§9.3 |
| **发布与回滚只在内网门户上点**（门户「发布」对话框；GitHub「发布 / 回滚 / 状态」表单 `templates/workflows/` 兜底）；**项目里没有部署脚本**。版本号：只修 bug → patch；有新功能 → minor；不兼容（接口、数据、配置要跟着改）→ major。应急用运维终端的 `melon status / rollback / config`（运维仓库 `workstation/bin/melon`，不构建、不产生新版本） | ✓ | ✓ | | §5.1、§9.3 |
| `scripts/ci-test.sh`（`stacks/<栈>/ci-test.sh`）：不碰外网和真实数据，含 /health 冒烟 | ✓ | ✓ | 有测试就要 | §9 |
| `.github/workflows/`（`templates/workflows/`）：`ci`（melon-ci pr-check，自带读私有包的令牌）、`release`、`rollback`、`status` | ✓ | ✓ | `ci`；Node 库另加发布表单（melon-ci `npm-release`，发到 GitHub Packages，`package.json` 的 `version` 固定 `0.0.0`、版本号按 tag 注入） | §9.3 |
| **镜像必须进镜像仓库**：CI 构建 → 推镜像仓库（用哪家是平台事实，见运维仓库 `registry/sites.yaml`）→ 节点部署入口按摘要拉取（melon-ci `@v2` 没配就失败，不再经 SSH 上传） | ✓ | ✓ | | §5.1 |
| GitHub 仓库设置（`templates/github/settings.json`，`scripts/github-apply.sh` 应用 / `--check` 核对）：分支保护、合并方式、production 环境 | ✓ | ✓ | | §9.3 |
| 注册表 `registry/services/<名>.yaml`（字段以 `_schema.yaml` 为准） | ✓ | ✓ | | §1、§9.1 |
| 登记到门户（运维仓库 `portal/config.json`）：每一端按端类型选发布流水线 `ends[].pipelines.release.use`——服务端 `server-release`、桌面端 `desktop-release`、小程序 `mp-release`。**每一端都登记 `ends[].paths`**（这一端产物的代码目录与构建脚本，按前缀匹配，变更记录据此关联发布）和 `"auto_release": false`——**变更合并后不自动发布**，发布一律在门户流水线上由人点 | ✓ | ✓ | | §9.3 |
| 可观测：JSON 日志带 trace_id、OTel（`OTEL_*` 由 compose 注入）、指标命名 `<服务>_<领域>_<事件>_total` | ✓ | | | §8 |
| 运营后台 / 管理界面：只在内网（`<服务>.in.melonkid.cn`，经网关统一认证：设备 + 门户会话 + 门户分配的项目权限），**不做自己的账号密码**——凭网关转来的门户身份（请求头 `X-Melon-Uid` / `X-Melon-User` / `X-Melon-Emp` / `X-Melon-Name` / `X-Melon-Role`）统一登录，按门户账号 id 关联、第一次进来自动建；公网入口清掉 `X-Melon-*`、管理路径 404（运维规范 §6.6） | ✓ | | | §6 |
| 日志与错误上报（运维仓库 `docs/11-logging.md`）：stdout 一行一条 JSON（`ts` / `level` / `service` / `version` / `trace_id` / `event` / `msg`），请求日志一请求一条；追踪号 `X-Request-Id`（响应头回传，错误响应体带 `traceId`）；密码、token、手机号等脱敏；客户端只报 warn / error，gzip 批量发 `POST /api/v1/client-logs`。Node 服务端、浏览器、uni-app **用公共包 `@imelonkid/common`**（钉确切版本；各端 `.npmrc` 指向 GitHub Packages、令牌走 `NODE_AUTH_TOKEN`；Dockerfile 用 BuildKit secret `npm_token`；发布表单加 `packages: read`；包设置里授予本仓库读权限）。其他技术栈按规范自行实现 | ✓ | | | §8 |
| **第三方镜像**（数据库、缓存等）：也从镜像仓库拉，写 `<镜像仓库>/<命名空间>/<名>:<版本>@sha256:…`。先在运维仓库 `registry/mirror-images.txt` 登记，「同步第三方镜像」用 skopeo 复制到镜像仓库；**摘要以同步结果（同步摘要页）为准**，不一定等于 Docker Hub 上的（个别官方镜像镜像仓库只收 linux/amd64）。**不直接用 Docker Hub**：国内节点拉不动，旧摘要会被回收，灾备重建会失败 | ✓ | ✓ | | §5.1、§5.2 |
| **管理命令**（发邀请码、停用账户、查用量这类日常运营操作）：做成服务主程序的子命令（如 `<程序> invite create`），在运行中的容器里执行、直接读写数据目录；一次性凭据（邀请码、临时口令）**只打印到标准输出**，不写日志；参数不含空格、只用 ASCII；不可逆的操作（删数据、导出）不做成管理命令。**不开对公网的管理接口**。调用方式：在运维仓库部署入口的服务 conf 登记 `ADMIN_SERVICE` / `ADMIN_CMD` / `ADMIN_ALLOW`，由运维终端 `melon admin <服务> <子命令…>` 执行（只认登记过的子命令，留操作记录）；不 `ssh … docker exec` | 有就要 | | | §6、§9 |
| **用户上传的文件**（头像、图片等）一律放对象存储（OSS / COS，S3 兼容接口），**不存服务的数据目录**；子账号按前缀最小权限（只能读写本服务的前缀）、**没有删除权限**；阿里云 RAM 策略的资源用新版 ARN `acs:oss:oss-<地域>:<主账号ID>:<桶>/<前缀>/*`，配完先实测上传 | ✓ | | | §5.8 |


## 技术架构与选型（强制）

**所有项目按本章选技术栈和架构，不各自发挥。**取业界最常用、最成熟、招人和找资料最容易的方案；一个场景只定一个默认，少数场景给出「允许」。现有项目不合规的列入迁移，大改时迁（见本章末）。

### 架构

| 项 | 标准 |
|---|---|
| 形态 | **模块化单体**：一个产品一个服务端，按业务域分模块（NestJS module），模块之间走服务接口、不跨模块直接查表。不拆微服务——要拆先写理由并经同意 |
| 仓库 | **一个产品一个仓库**，多端放 `apps/<端>`（`server`、`admin`、`miniapp`、`desktop`、`harmony`、`web`），pnpm workspace；各端独立 tag、独立发布（见「多端」） |
| 运营后台 | 前端构建产物打进服务端镜像、与服务端同一个 tag 发布（服务端在 `/admin/` 提供），只在内网入口开放 |
| 服务端无状态 | 状态只在 MySQL、Redis、对象存储；本地磁盘只放临时文件。配置全走环境变量（`.env`），同一个镜像在主、备站点都能跑 |
| 接口 | REST + JSON，前缀 `/api/v1`；统一响应体 `{ code, message, data, traceId }`，业务错误码按域分段；OpenAPI（`@nestjs/swagger`，生产环境关闭文档页）；入参一律校验（`class-validator`） |
| 认证 | C 端：JWT（短期访问令牌 + 刷新令牌）；运营后台：网关统一认证（`X-Melon-*`，见「运营后台」），不做自己的账号密码 |
| 实时推送 | WebSocket（NestJS Gateway + Socket.IO），确有需要才上 |
| 异步任务 | 定时：`@nestjs/schedule`；队列：BullMQ（Redis）。不引 RabbitMQ / Kafka |
| 部署 | Docker + Compose，单机单服务，镜像进镜像仓库按摘要上线（见「发布」）；不上 Kubernetes |

### 技术选型

| 场景 | 默认（必须） | 允许（写清理由，无需例外审批） |
|---|---|---|
| 语言 | **TypeScript**（`strict`），前后端、库统一 | Python：AI 推理 / 数据处理类服务、运维脚本 |
| 运行时与包管理 | Node.js 22 LTS；pnpm（corepack 钉版本）、pnpm workspace | — |
| 服务端框架 | **NestJS** | AI / 数据类 Python 服务用 FastAPI |
| 数据库 | **MySQL 8**（阿里云 / 腾讯云同款，运维成熟） | SQLite：桌面 / 手机客户端本地存储、单机内部小工具 |
| ORM 与迁移 | **Prisma**（`prisma migrate`，迁移向后兼容：先扩展、再收缩） | — |
| 缓存 / 锁 / 队列 | **Redis 7** | — |
| 对象存储 | S3 兼容接口（`@aws-sdk/client-s3`），阿里云 OSS / 腾讯云 COS 换云只改配置；不用厂商专有 SDK | — |
| 运营后台 / 管理界面 | **Vue 3 + Vite + Element Plus + Pinia + Vue Router**，HTTP 用 axios 统一封装 | 没有构建步骤的平台小工具：仓库内固定版本的 `vue.global.prod.js` |
| 小程序 | **uni-app（Vue 3 + Pinia + TypeScript）** | — |
| 原生 App | **鸿蒙 ArkTS**（DevEco） | iOS / 安卓原生暂不做 |
| 桌面 | **Electron + electron-builder**，界面 Vue 3 + Vite | — |
| 官网 / 博客 | Astro | 文档站：VitePress |
| 日志与错误上报 | `@imelonkid/common`（见上表） | Python：按规范自行实现 |
| 测试 | **Vitest**（NestJS 12 与 Vite 官方脚手架的默认，各端统一）；浏览器端到端 Playwright | — |
| 代码检查与格式 | 跟随官方脚手架：服务端 oxlint + Prettier（`nest new` 默认）；Vue 端 ESLint + Prettier（`create-vue` 默认） | — |

### 数据库部署（MySQL）

| 项 | 标准 |
|---|---|
| 默认 | **自建**：Docker 跑官方 `mysql:8` 镜像（经镜像仓库、钉摘要），不额外购买云数据库 |
| 实例 | **每个节点一个共享实例**，每个项目**独立的库 + 独立账号**（只授权自己的库；备份另建只读账号）。不按项目各起一个 MySQL——每个实例约 400MB 内存，节点都是 2C / 3.5G～7.8G 的小机器 |
| 共享实例的位置 | 节点上的平台组件（运维仓库管理，像日志采集一样按节点安装），只在节点内网 / wg 上监听，不开公网端口；项目 compose 只写连接串，不再自带 mysql 服务 |
| 过渡 | 节点上只有一个项目用 MySQL 时，允许暂时放在该项目自己的 compose 里；**第二个项目上同一节点前**，先迁成共享实例 |
| 备份与灾备 | 按规范 §7：只读账号 `mysqldump --single-transaction` 定时备份进异地对象存储；T0 / L2 用 binlog 复制到备站点；定期做恢复演练 |
| 何时改用云数据库（阿里云 RDS / 腾讯云 CDB） | 满足任一条：① 有真实用户与收入，丢数据的代价超过云数据库月费；② L2 热备（binlog 复制到备站点）自己维护跟不上；③ 节点内存不够。改用云数据库只换连接串（Prisma 不变），并在注册表与运维仓库登记 |

### 例外与迁移

- **例外**：上表没有、或要用「默认 / 允许」以外的方案，在项目 README「技术选型例外」写明（公开仓库写在 `docs/MAINTAINING.md`）：用什么、为什么、谁同意的（用户本人）。没有例外记录就按默认。
- **平台项目**按 `docs/09-projects.md` 里各自的约定，也要在各自 README 写明。
- **存量项目不合规的**：在注册表 `known_gaps` 记一条「技术选型：现状 → 目标」，大改该端时迁，不为迁移单独停功能开发。
- `check.sh` 对能机械判断的给 △（服务端不是 NestJS、运营后台不是 Vue、服务端镜像不是 Node 22 等）。

## 技术栈模板（`templates/stacks/`）

| 栈 | 文件 | 约定 |
|---|---|---|
| `python` | `Dockerfile`、`health.py`、`ci-test.sh` | `python:3.13-alpine`；入口 `app/main.py --data /data --port 8080`；只用标准库时不要 requirements.txt |
| `nestjs` | 完整骨架（见目录内 README）：`package.json` + 锁文件、`src/`（`main.ts`、统一响应体与错误码、Prisma、`/health`）、`prisma/`、Vitest、oxlint、Prettier、`Dockerfile`、`scripts/ci-test.sh`、`npmrc` | **Node 服务一律用它**（基线 v3）。TypeScript（ESM）+ Node 22 + NestJS 12 + Prisma 7（MySQL 8）；`node:22-alpine` + pnpm 10.32.1；依赖 `@imelonkid/common`（钉确切版本）；Dockerfile 装依赖挂 BuildKit secret `npm_token`；镜像启动先 `prisma migrate deploy`；CI 测试起临时 MySQL 跑端到端 |
| `static` | `Dockerfile`、`Caddyfile`、`ci-test.sh` | 构建产物在 `dist/`，Caddy 提供并在 `/health` 返回版本；**静态站也按镜像发布**，与服务同一条 tag 发布 / 回滚路径 |

新增技术栈 = 在 `stacks/` 加一个目录（至少：Dockerfile、健康检查、ci-test.sh），并在本表登记。`python` 栈只用于基线允许的场景（AI / 数据类、平台小工具）。

## 多端（服务端 + 网页 + 桌面 + 手机，同一仓库）

在「服务」基础上加 `templates/multi-end/`：各端独立 tag（`server-v` / `desktop-v` / `harmony-v`），网页界面由服务端提供，`/api/health` 带 `minClient`，客户端发布脚本共用 `lib-release.sh`。细则见 `SKILL.md`「多端项目」。其中 macOS 桌面端遵循下文的 tag 校验与分发规则。

### 小程序端（多端项目里的一端，2026-10-15）

适用：服务端 + 微信小程序（uni-app 等）同一仓库。小程序装在用户手机上、要过微信审核、收不回来，所以和服务端分开发布。模板 `templates/multi-end/release-mp.sh`、`release-mp.yml`。

| 项 | 要求 |
|---|---|
| 目录与 tag | `apps/miniapp`；tag `mp-vX.Y.Z`，与 `server-v` 各自独立 |
| 发布 | 门户「发布」（流水线 `mp-release`；GitHub「发布小程序」表单兜底）→ melon-ci `mp-release@v2`：门禁（发布窗口、main 的 CI 全绿）→ 打 tag → 从 tag 构建 → **经部署入口在固定 IP 的主机上上传为体验版**（`deploy-agent mp-upload`，用 `miniprogram-ci`，机器人号固定）→ GitHub Release 记录版本说明 |
| 上传密钥 | 微信「代码上传密钥」只放在上传主机（运维仓库登记，root 所有、部署入口可读），**不进 GitHub**；微信后台开 IP 白名单，只放上传主机的 IP |
| 提审与上线 | 微信没有提审 / 查线上版本的接口：体验版测过后在微信后台提审、审核通过后全量发布；门户流水线「提审」「发布上线」两个节点由人在门户上确认（记在发布说明里） |
| 回滚 | 微信后台「版本回退」（只能回到上一个线上版本）；不行就修复后发 patch |
| 版本号 | 构建时注入（`VITE_APP_VERSION` = tag 去掉前缀），不改源码；上传时 `version` 同 tag，`desc` 是版本说明 |
| 环境 | 接口域名等按构建模式注入（`.env.production` 只放非秘密的公开地址）；**小程序代码里不放任何密钥**（AppSecret、商户密钥只在服务端） |
| 兼容 | 服务端 `/api/health` 带 `minClient.mp`；小程序启动时比对，低于就用 `wx.getUpdateManager` 强制更新。服务端至少兼容上一个小程序版本，新小程序全量后才提高 `minClient.mp` |
| 上线准入 | 合法域名（request / uploadFile / downloadFile）只配 HTTPS 正式域名；隐私保护指引与实际收集的信息一致；类目、备案、微信认证（`docs/` 里一张清单） |

## 桌面应用（独立客户端，没有自己的服务端）

适用：只有桌面端、靠别的平台接口工作的客户端。与「多端」里的桌面端区别是：没有服务端下载站，安装包和版本清单都放对象存储。模板在 `templates/desktop/`。

| 项 | 要求 |
|---|---|
| 技术栈 | 默认 Electron + electron-builder（Mac arm64 先行；界面 Vue 3 + Vite）；`package.json` 的 `version` 固定 `0.0.0`，**版本号构建时注入**（`-c.extraMetadata.version`）。走「技术选型例外」的（如原生 App）照样用下面的发布与分发，只是打包换成打包钩子 |
| 打包 | 发布脚本 `scripts/release-desktop.sh`（模板）按技术栈二选一：默认 electron-builder 出 dmg；**项目有 `scripts/package-desktop.sh`（模板）就交给它**——参数 `<版本号> <tag> <输出目录>`，产出至少 ad-hoc 签名的 `<产品名>.app`，版本号构建时注入（`Info.plist` 的 `CFBundleShortVersionString` = 版本号、`CFBundleVersion` = tag；随应用分发的命令行工具同样注入），发布脚本统一做成 dmg。构建前要编译的东西放 `scripts/prebuild.sh`；**打包后检查产物放 `scripts/verify-build.sh`**（随应用分发的文件缺一个就不发布）。脚本里变量后紧跟全角字符一律写 `${…}` |
| 发布 | `.github/workflows/release-desktop.yml`（模板）→ melon-ci `desktop-release@v2`，`tag-prefix: v`、`manifest: oss`；要编译 Go 就填 `go-version`；构建机默认 `macos-14`（Electron 够用）；**原生 App 填 `runner: macos-26`**（与用户在用的 macOS 同代的 SDK）——macOS 按 App 链接的 SDK 决定外观，SDK 旧了在新系统上按旧外观运行（没有液态玻璃、`MenuBarExtra` 面板内容变高时窗口不跟着变、被裁掉），编译能过也看不出来。各构建机默认的 Xcode / SDK 以 GitHub 构建机镜像为准（2026-11 实测：`macos-14` → SDK 14.5，`macos-15` → 15.5，`macos-26` → 26.5），写明版本号、不用 `macos-latest`（会悄悄换）；tag `vX.Y.Z`；门禁检查发布窗口与所选 main 提交的基础 CI。门户和仓库发布入口共用同一套 tag 校验与分发门禁 |
| 正式签名（可选） | 发布表单 `sign: true`：流水线把 Developer ID 证书导入临时钥匙串，经环境变量 `SIGN_IDENTITY` 交给打包（`package-desktop.sh` 用它签 `.app`，带 `--options runtime --timestamp`；没有就 ad-hoc），构建完再签 dmg、公证、钉票据。用户下载后直接打开、不被系统拦截。**dmg 在 build 之后还会变，安装包的 `sha256` 在 publish 阶段算**（模板已如此）。缺签名 Secret 时流水线直接失败，不悄悄退回 ad-hoc。证书到期前续签并更新 Secret |
| 分发 | 对象存储 `<桶>/<名>/desktop/`：安装包 `<产品名>-<版本>-arm64.dmg` 先传，版本清单 `latest.json` 最后传（`Cache-Control: no-cache`）；GitHub Release 存档。子账号**只能写**这个前缀、**没有删除权限**（策略模板 `oss-ram-policy.json`，新版 ARN `acs:oss:oss-<地域>:<主账号ID>:<桶>/<名>/desktop/*`）；桶给这个前缀开**匿名只读**，其他前缀不开。`release-desktop.sh oss-test` 验证能写、公网能读 |
| 版本清单 `latest.json` | 样例 `latest.json.example`：`version`（X.Y.Z）、`tag`、`date`、`notes`（与上一个 tag 之间的提交说明）、`files.{arm64}`（安装包公网地址）、`sha256.{arm64}`。**只增字段不改字段**（已装出去的客户端按它判断更新） |
| 客户端更新 | 启动 10 秒后、之后每 6 小时读一次 `latest.json`（地址写在客户端里，不经服务端）；`version` 按语义化版本**大于**自己的版本（构建时注入的那个）才提示，显示 `notes`，点「下载」用系统浏览器打开 `files.arm64`；可以「跳过这个版本」；读失败静默、下次再试。没有 Apple 开发者签名做不了静默安装，写进 README 的已知限制 |
| GitHub 设置 | `scripts/github-apply.sh imelonkid/<名> --kind desktop`：合并方式、main 分支保护（与服务相同的四项检查）、production 环境（只允许 main）；`--check --kind desktop` 核对 |
| production 环境 | 变量 `OSS_BUCKET`、`OSS_ENDPOINT`；Secret `OSS_ACCESS_KEY_ID`、`OSS_ACCESS_KEY_SECRET`；开了正式签名再加 `MACOS_CERT_P12_BASE64`、`MACOS_CERT_P12_PASSWORD`（Developer ID Application 证书连私钥导出的 p12）、`NOTARY_KEY_P8_BASE64`、`NOTARY_KEY_ID`、`NOTARY_ISSUER_ID`（App Store Connect API 密钥，公证用）。都由用户本人 `gh secret set … --env production` 写入，值存 1Password `ops/<名>/prod`。不需要部署入口 |
| CI | `ci.yml`（pr-check）+ `scripts/ci-test.sh`：只跑不需要图形界面的检查与测试，不碰外网和真实数据。模板是 Electron 的（语法检查 + `node --test`，不下载 Electron）；其他技术栈换成它的单测（如 `go vet` + `go test`）。PR 和合入 main 只跑 Linux 基础四项检查（密钥扫描、运维规范、测试、镜像构建），依赖 macOS 的验证集中在 tag 阶段 |
| 门户 | 运维仓库 `portal/config.json` 的 `services` 加一条（模板 `portal-service.json`：`pipelines.release.use: desktop-release`，任务名按 melon-ci `desktop-release`；`online` 读 `latest.json` 的 `tag`），`portal/push.sh` 推上去；门户令牌的仓库范围包含本仓库 |
| 注册表 | 不部署到服务器，不登记 `registry/services/`；它依赖的服务端接口写进 CLAUDE.md「契约」 |

### macOS tag 校验与分发

本节适用于独立和多端项目的 macOS 桌面应用。门户发起、GitHub Actions 手动发起或其他已授权入口执行相同门禁。

1. 选定已通过基础 CI 的 main 提交，推送版本 tag。tag 固定候选版本与提交；GitHub Release 和分发记录标记发布状态。
2. 检出该 tag，在 macOS 上执行项目已有的原生测试、实际分发渠道的构建和产物校验。桌面模板可在 `scripts/prebuild.sh` 中运行原生测试，用 `scripts/verify-build.sh` 校验打包产物。验证实际分发的同一份产物。
3. 全部校验通过后才能分发，发布安装包和更新清单，并创建 GitHub Release。校验失败时保留 tag 和日志，沿用上一个已发布的下载清单。
4. 临时环境故障可重跑同一 tag；需要修改代码时经 PR 合入 main，用新的版本 tag。已推送的 tag 保持原提交。校验通过后若发布失败，重试发布步骤时复用已校验的产物；产物不可用时从原 tag 重建并重新校验。

## Hero 宣传页（统一门户交付，v4 新增 / 统一多站仓库）

适用范围与下节纯静态宣传页一致：只有公开页面及资源，没有后端、用户数据、密钥或登录。Hero 是应用登记的一个端，不是门户内硬编码的应用；新接入默认用本方式，旧静态页不自动迁移。**多产品 Hero 宣传页默认统一收口在私有仓库 `imelonkid/melon-pages`**（按 `site/<域名>/` 分目录、`sites.yaml` 登记），日常维护与新站接入流程见 `hero-pages` skill；单仓独立接入（`templates/page/release-page.yml` + `hero-end.json`）继续向后兼容。此节规定目标契约，须完成 melon-ci、门户及运维程序的配套发布和首次验收后才能启用，不因基线 PR 合并就视为线上已支持。

| 项 | 标准 |
|---|---|
| 统一多站仓库（默认） | 私有仓库 `imelonkid/melon-pages` 统一承载各产品 Hero 页：`site/<域名>/` 放各站页面与版本化资源，`site/shared/` 放跨站共享资源（Nginx `alias` 暴露，严禁软链接），根 `site/index.html` 不可缺；根目录 `sites.yaml` 登记全部站点元数据，`scripts/ci-test.sh` 做离线体积与资源校验。全站合计 ≤ 64 MiB，`/assets/` 30 天缓存须改文件名版本号（如 `hero-v1.css`） |
| 边缘路由（零额外进程） | `TYPE=page` 静态交付，不起容器。纯 Hero 域名统一由边缘 `hero-pages.conf` 的显式白名单 `map $host` 路由到 `<站点目录>/current/<域名>`（未命中返回 404）；混合 API + Hero 域名在各自 `<域名>.conf` 保留 `/v1/`、`/health` 转发给后端，静态部分指向 `<站点目录>/current/<域名>`。两类配置均须精确匹配 `location = /.page-release.json` 用 `alias <站点目录>/current/.page-release.json` 暴露发布版本并禁止缓存，屏蔽隐藏文件 `/.` |
| 接入 | 在运维侧服务注册表登记站点；在现有 `portal/config.json` 对应应用的 `ends[]` 增加 `end: hero`，选 `pipelines.release.use: page-release`；统一多站仓库（`melon-pages`）或独立应用沿用现有 `services[]` 登记，不另建注册系统。登记 `page.service`、`page.project`、`page.source`；回滚入口为 `internal:page-rollback` 并选 `page-rollback`，不触发 GitHub。模板见 `page/hero-end.json` |
| 同步与界面 | 提交登记后运行运维仓库 `portal/push.sh`；门户下一轮采集按登记端展示，默认全量间隔 600 秒，另有采集耗时；无需重启门户。不为单个应用写代码分支，不承诺精确 600 秒可见；GitHub 令牌仓库授权与项目成员权限照常生效 |
| 流程 | 门户发起 → GitHub 打包上传 OSS → 门户确认构建成功 → 运维中心受限程序经内网调用目标部署入口 → 目标下载、校验、切换版本 → 健康检查。主机与端口从私有运维登记读取，电脑只经 Vine 接入 |
| GitHub | 表单 `release-page.yml` 调用独立 `page-release`；检查 main CI、发布窗口并打 `page-vX.Y.Z`，仅归档页面目录。生产环境限定 main；权限 `contents: write`、`checks: read`。**不配置或使用主机 SSH 凭据** |
| 制品 | `<项目>/page/<tag>/site.tar.gz` 与 `manifest.json`，包先清单后上传。清单 `melon-page/v1` 绑定 repo、project、tag、commit、path、archive、sha256、size；同 tag 内容不可覆盖。门户只接受对应成功 run 的交付凭据，不能用可变 latest 代替 |
| OSS | 只给项目页面前缀上传与匿名读取权限；复用项目已有上传账号时追加策略，保留原桌面端策略。GitHub 复用 `OSS_BUCKET`、`OSS_ENDPOINT`、`OSS_ACCESS_KEY_ID`、`OSS_ACCESS_KEY_SECRET`；运行时不需 AK。条件写入的覆盖保护须核对桶版本控制状态，不得自动改全桶设置 |
| 门户与执行程序 | 门户继续主动查询 GitHub，写关联执行/run/tag/commit/清单摘要的请求，读运维执行结果；不 ssh、不读部署私钥、不执行主机命令。独立运维程序按服务登记校验并串行执行，部署身份只留内网，入口绑定来源和单服务强制命令，禁止 shell 与转发；网络授权需单独审阅和下发 |
| 上线 | TYPE=page，不起容器；只下载登记的 OSS 前缀，校验来源、版本、哈希、≤64MiB、普通文件/目录与根目录 index.html，再原子切换 current。健康检查失败恢复旧版并记录原因；保留最近 5 版。GitHub 上传成功不等于发布成功 |
| 回滚与验收 | 门户调用同一内网执行程序选择保留 tag，不重新构建。最终检查首页、资源和线上版本（`/.page-release.json`）。每阶段记录耗时、结果和关联标识；超时先核对实际状态，避免重复部署。保持现有 Gatus 首页、证书与时延探活 |
| 模板与生效 | `page/release-page.yml`、`page/hero-end.json` 为接入模板；使用前确认引用的独立工作流及门户 page-release 已发布。项目维护文档注明登记、变量用途与上线验收；不在公开仓库写主机事实。不再从本机脚本产生新 Hero 版本；多站维护与 QA 细则见 `hero-pages` skill |

### 存量静态页迁移

旧方式继续可用，不因升级基线而自动切换 Drip 等已上线页面。迁移时先完成登记、权限、执行程序和回滚验收，再变更项目发布说明及脚本入口；未验收前不删除旧入口、不把 `.melon-baseline` 改成 v4 来宣称已经迁移。所有项目先查基线，偏离条款须由用户决定修订基线或特殊放行。

## 存量静态宣传页（原 v3 方式，2026-11-03）

适用：App 的产品介绍 / 下载页这类**纯静态页面**——只有 HTML、CSS、图片、少量前端脚本；**没有后端接口、没有用户数据、没有密钥、没有登录**。有任何一样就不是宣传页，按「服务」或「静态站」（镜像）走。页面通常放在产品仓库的 `site/` 目录，和产品一起维护。

| 项 | 标准 |
|---|---|
| 不起容器、不走门户 | 节点的反代直接出文件；发布用项目里的 `scripts/deploy-page.sh`（模板 `templates/page/deploy-page.sh`，改 `NAME`、`PAGE_DIR`），**这是「项目里没有部署脚本」的唯一例外** |
| 发布 | `deploy-page.sh patch / minor / major`：只在已推送的干净 `main` 上，打 `page-vX.Y.Z` 并推到 GitHub，再调用部署入口上线；页面目录自上一版没改动就拒绝（`FORCE=1` 才发）。`deploy-page.sh page-vX.Y.Z` 上线已有 tag |
| 上线方式 | 部署入口（`TYPE=page`）**只从 GitHub 上该 tag 取页面目录**，调用方传不进文件；逐项检查（≤ 64MB、只许普通文件和目录、根目录有 `index.html`）后放到 `<站点目录>/releases/<tag>/`，**原子切换** `current` 软链接；保留最近 5 版 |
| 回滚 | `deploy-page.sh rollback [page-vX.Y.Z]`：切回保留的旧版本，秒级；切换后首页访问不正常会自动切回 |
| 谁能发布 | 只有部署入口登记了钥匙的人（运维仓库 `agent/authorized/`）。开源仓库也安全：外部贡献只能提 PR，内容进 `main` 要审核；没有钥匙调不了部署入口。脚本里没有坐标，部署入口地址来自环境变量 `PAGE_DEPLOY_SSH` |
| 反代 | 模板 `templates/page/edge.conf` → 运维仓库 `network/edge/<节点>/<域名>.conf`：80 跳 HTTPS；443 `root <站点目录>/current`，`index.html` 不缓存、`/assets/` 长缓存、HSTS |
| 部署入口登记 | 模板 `templates/page/agent.conf` → 运维仓库 `agent/services/<节点>/<名>.conf`（`TYPE=page`、`PAGE_PATH`、`HEALTH` 填公网首页）→ `agent/install.sh <节点>`（建目录、生成只读部署密钥并登记到仓库） |
| 监控 | 不需要 `/health` 和版本号；Gatus 一条：公网首页 200、响应时间、证书到期（告警写节点 · 域名 · 预案「静态宣传页」） |
| 登记 | 注册表 `registry/services/<名>.yaml`（`deploy.type: page`，tier T2，可从 tag 重建）；不登记门户 |
| 不需要 | Dockerfile、compose、`/health`、镜像仓库、production 环境、门户发布流水线 |

## 基线升级

- **v4**（2026-11-06）：经用户明确批准，新增统一 Hero 交付方式：应用登记 Hero 端 → 门户 → GitHub 制品 → OSS → 内网受限部署 → 健康检查；原静态页方式仅供存量使用，按需迁移，不修改既有服务端或桌面端流水线。配套能力上线验收前不启用新方式。

- **例外**（登记在项目的注册表 `known_gaps`）：鸿蒙客户端暂时只能本机构建签名（`scripts/release-harmony.sh`），等 AGC 证书与 CI 就位后上线上
- 基线只在本仓库（melon-skills）升级：改模板 → 升版本号（`templates/melon-baseline` 与本文标题）→ 在下方「变更」写明新增 / 改动了什么、已有项目怎么跟进
- 已有项目跟进后改自己的 `.melon-baseline`；`check.sh` 会对落后的项目给出 △

## 变更

- **v6 增补**（2026-12-11，2026-12-13 细化）：明确运行密钥是否进 1Password 的分类边界——**必须进 1Password** 的仅限三类：① 外部第三方凭据（云厂商 AK/SK、OSS/ACR、微信/大模型/企微等外部 API Key、证书私钥）；② 持久化数据与加密主密钥（数据库密码、restic 仓库密码、age 主私钥、数据加密密钥）；③ 人工登录与运维主凭据（云控制台账号、VNC/root/`sudo` 密码、SSH 主私钥、门户/GitHub 凭据）。**免进 1Password**（丢失或重装后可随时随机换新、不影响历史数据解密且不依赖外部第三方重新签发）：① 单机临时签名/当日去重盐；② 内网自建组件间可轮换的内部鉴权令牌（如监控心跳令牌、内网采集/Webhook 共享串）。免入项直接在目标主机（或关联双端）随机生成写入 `.env`（`0600`，全程零回显、不进对话与日志），重装时直接换新，在私有注册表标注为 `host-generated`。不升基线版本号。

- **v6 增补**（2026-11-27）：Hero 宣传页补充统一多站静态仓库 `imelonkid/melon-pages` 架构（`site/<域名>/`、`site/shared/`、根 `site/index.html`、`sites.yaml`）与边缘零进程路由规则（纯 Hero `hero-pages.conf` 显式 `map $host` 白名单、混合域名 `<域名>.conf` + `/.page-release.json` `alias`），并新增专用维护技能 `hero-pages`。保持对单仓 `TYPE=page`、`check-hero.py` 与存量 `deploy-page.sh` 的向后兼容；不升基线版本号。

- **v6**（2026-11-24）：新业务从首次上线起使用 r-nacos 维护普通运行配置。存量业务从 GitHub 变量、主机 `.env` 等现有来源分批迁移，核对并验证每批实际生效后停用旧写入入口。运行密钥留在 1Password，发布密钥使用 GitHub Secrets。详见运维仓库 `docs/12-config-center.md`。

- **v5**（2026-11-11）：macOS 桌面应用的 PR 与 main 合并只跑基础 CI，原生测试、构建及产物校验统一移到 tag。存量 macOS 项目先接入并验收 tag 校验和分发门禁，再同步移除 PR 的 macOS 任务与对应必过项。

- **v3 增补**（2026-11-02）：「桌面应用」**原生 App 的构建机用 `macos-26`**——默认 `macos-14`（SDK 14.5）构建的原生 App 在 macOS 26 上按旧外观运行：没有液态玻璃、菜单栏面板展开后被裁，编译和公证都正常、只有装上才看得出来；`macos-15` 默认 SDK 也只有 15.5。`release-desktop.yml` 模板的注释同步。已有原生桌面应用：发布表单加 `runner: macos-26`，发一个 patch

- **v3 增补**（2026-11-02）：**公开仓库的 README 面向用户**——模板 README 里的运维内容（上线准入、GitHub production 环境、技术选型例外、发布与回滚、已知限制）在公开仓库放 `docs/MAINTAINING.md`，README 只写产品、也不链接它；`check.sh` 的「技术选型例外」在 README 或 `docs/MAINTAINING.md` 里都认。已有公开仓库：把 README 里的这些章节挪到 `docs/MAINTAINING.md`

- **v3 增补**（2026-11-02）：「桌面应用」补上**正式签名**（melon-ci `desktop-release` 的 `sign: true`）——production 环境的签名与公证 Secret 清单、`package-desktop.sh` 有 `SIGN_IDENTITY` 就用 Developer ID 签名（hardened runtime + 时间戳）、`release-desktop.yml` 模板加 `sign` 的注释。**修复**：`release-desktop.sh` 模板在 build 阶段算 dmg 的 sha256，开了签名后流水线还会签 dmg、钉票据，`latest.json` 里的 sha256 就和实际安装包对不上——改为 publish 阶段算。已有桌面应用：发布脚本里把 sha256 从 `build` 挪到 `publish`（按新模板）；要正式签名的，按上面加 Secret 并在发布表单打开 `sign: true`

- **v3 增补**（2026-10-30）：新增「管理命令」——服务的日常运营操作做成主程序子命令，经部署入口 `admin`（运维仓库 deploy-agent v9）与运维终端 `melon admin` 执行，子命令在部署入口 conf 的 `ADMIN_ALLOW` 登记。已有服务：有管理命令的登记 `ADMIN_*`；说明里写「`ssh … docker exec`」的改成 `melon admin`

- **v3 增补**（2026-11-03）：新增「静态宣传页」一类——纯 HTML 宣传页不起容器、不走门户，用项目里的 `scripts/deploy-page.sh`（模板 `templates/page/`）打 `page-v*` tag 后调用部署入口（`TYPE=page`）从 GitHub 取页面上线、原子切换、可回滚；反代与部署入口登记模板同目录。已有宣传页：rsync 之类的上传脚本换成模板
- **v3 增补**（2026-10-28）：PR 合并或关闭后分支作废，后续改动从最新 main 开新分支（CLAUDE.md 模板同步；门户「待处理」列出「PR 已合并后又有提交」的分支）。已有项目：CLAUDE.md 补这一条
- **v3 增补**（2026-10-23）：「桌面应用」补全——打包钩子 `scripts/package-desktop.sh`（走技术选型例外的原生 App 等，发布脚本统一做 dmg）、版本清单 `latest.json` 字段约定、客户端更新规则、OSS 子账号策略模板（只写前缀、不能删、新版 ARN）、门户登记模板；`check.sh` 按发布表单识别桌面应用（不再只认 Electron）。基线里去掉具体项目名。门户登记每一端都写 `paths` 与 `"auto_release": false`（模板已加）：变更合并后不自动发布，发布在门户流水线上点。已有桌面应用：发布脚本换新模板（Electron 项目行为不变）

- **v3 增补**（2026-10-21 晚）：`templates/stacks/node`（原生 Node + `src/server.js`）换成 **`templates/stacks/nestjs`**——NestJS 官方脚手架为底的完整骨架（ESM、Vitest、oxlint、Prisma 7 + MySQL、统一响应体与错误码、`/health`、Dockerfile、起临时 MySQL 的 ci-test.sh），已在 node:22 与 MySQL 8.4 上跑通。测试与代码检查跟随官方脚手架：服务端 **Vitest + oxlint**（不是 Jest + ESLint）；`ci.yml` 传 `node-version: "22"`

- **v3**（2026-10-21）：新增「**技术架构与选型（强制）**」——模块化单体、一个产品一个仓库（pnpm workspace）、REST `/api/v1` 统一响应体；TypeScript + NestJS + Prisma + MySQL 8 + Redis 7；运营后台 Vue 3 + Vite + Element Plus；小程序 uni-app；原生只做鸿蒙 ArkTS；桌面 Electron；对象存储 S3 兼容 SDK；Jest / Vitest / Playwright；ESLint + Prettier。默认之外的写 README「技术选型例外」。数据库默认由「没理由就 SQLite」改为 MySQL 8（SQLite 只用于客户端本地与单机小工具）；MySQL **默认自建、每节点一个共享实例、每项目独立库与账号**，满足条件再改用云数据库（见「数据库部署」）。`check.sh` 新增 △（服务端框架、运营后台前端、Node 版本）。已有项目：不合规项写进注册表 `known_gaps`（现状 → 目标），大改时迁；改完把 `.melon-baseline` 改为 v3

- **v2 增补**（2026-10-21）：对齐已上线的平台事实——发布 / 回滚只在内网门户上点（GitHub 表单兜底），版本号 patch / minor / major 口径；门户按端类型选流水线（`server-release` 用 `/health` 的 `version` = tag 验收、`desktop-release`、`mp-release` 两个人工确认）；日志规范要点与公共包 `@imelonkid/common` 的接入（`templates/stacks/node/` 加 `npmrc`、Dockerfile 挂 `npm_token`，发布表单加 `packages: read`）；运营后台身份头加 `X-Melon-Role`；第三方镜像摘要以同步结果为准；**用户上传文件一律对象存储**；**PR 一律以 main 为目标**；Node 库用 melon-ci `npm-release`。`check.sh` 新增几条 △（Node 端是否接公共包及其 `.npmrc` / 读包令牌、小程序端发布表单）。不升版本号；已有项目：按 △ 补，用户上传还存在数据目录的写进 `known_gaps` 并迁到对象存储

- **v2 增补**（2026-10-19）：**第三方镜像也必须来自镜像仓库**（钉版本 + 摘要，登记在运维仓库 `registry/mirror-images.txt`）；`check.sh` 拒绝 Docker Hub 镜像。基线文字不写具体云（「镜像仓库」「对象存储」，选型在运维仓库 `sites.yaml`）。现有项目没有第三方镜像的不用跟进；有的按上面改 compose

- **v2 增补**（2026-10-17）：README 模板加「GitHub production 环境」清单（每个变量 / Secret 的用途、对应运维侧哪条登记、谁写入）；GitHub 上没有备注字段。已有项目按实际情况补一张

- **v2 增补**（2026-10-15）：多端里新增「小程序端」（`templates/multi-end/release-mp.*`，melon-ci `mp-release`，部署入口 `mp-upload`）。不影响已有项目

- **v2 增补**（2026-10-15）：新增「桌面应用」类型（`templates/desktop/`，melon-ci `desktop-release` 的 `manifest: oss`）。只是加了一类项目，已有项目不用跟进，不升版本号

- **v2**（2026-10-14）：**本机不发版**——删掉 `templates/deploy.sh`，项目不再有 `scripts/deploy.sh`；发布走线上（表单或门户），应急只用 `melon status / rollback / config`；桌面端发布脚本去掉本机发版模式。跟进：删掉项目里的 `scripts/deploy.sh`，README / CLAUDE.md 的发布说明改为线上 + `melon`，`.melon-baseline` 改为 `v2`

- **v1**（2026-10-14）：首版。技术栈模板（python / node / static）、CLAUDE.md「边界（强制）」、`.melon-baseline`、GitHub 仓库设置（`templates/github/settings.json` + `scripts/github-apply.sh`）、**镜像必须进镜像仓库**（流水线表单改用 melon-ci `@v2`）
