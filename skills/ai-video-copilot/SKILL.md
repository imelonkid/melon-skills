---
name: ai-video-copilot
description: 基于 Google 全家桶（Antigravity + Google AI Ultra + Google Cloud 每月 $40 赠金 + 本地 FFmpeg）的通用 AI 影片生产工作流，内置独立视频项目目录规范、双轨成本分层、超额主动熔断机制以及基于 gemini-api CLI 的云端资产生产与预处理脚本。适用于制作任意题材的 AI 短片、宣传片、动画或分镜样片；当用户要策划剧本分镜、在 Google 生态内生图/生视频/配音/配乐、查询并控制 Ultra 订阅积分或每月 $40 美元赠金余额、或在超额时主动中断任务时触发。不用于产品 Hero 宣传页维护（改用 hero-pages）或纯阿里云 OSS 权限配置（改用 aliyun-oss-tools）。
---

# ai-video-copilot（Google 全家桶通用 AI 制片 Skill）

> [!IMPORTANT]
> **最高优先级红线（始终生效）**：
> 1. **严禁包外扣费（守住信用卡）**：仅允许在 Google AI Ultra 订阅积分与每月 \$40 开发者赠金（`Google Developer Program premium benefit`）包内消耗；**Ultra 积分仅限网页端/客户端/内置生图，API 无法扣除**；**标准 \$300 GCP 新手试用赠金不能用于 Gemini Developer API**，严禁计入预算；凡可能产生包外金额或无法确认余额的操作，必须立马阻断（Hard Stop）并给予明确警告。
> 2. **物料彻底隔离**：严禁将任何特定影片的物料写入 Skill 目录或公共脚本目录。
> 3. **先低清试错，再升高清**：动态视频默认先用 `360p/720p` 验构图和运动，导演确认后再升 `1080p/4K`。
> 4. **编辑重配音必剥离原声**：使用 `gemini-omni-1.2-flash` 编辑带原声的视频时，如需模型从零重做音效/配音，必须先用 `prep_video.py --strip-audio` 剥离音轨。

以「用户当导演把关，Agent 当技术制片兼剪辑师」的 Copilot 模式，完全基于 **Google 全家桶 + 本地 FFmpeg** 生产任意题材的 AI 影片。通过 **目录彻底隔离 + 视觉圣经 + 双轨预算熔断 + 云端生产执行层（`produce.py` / `prep_video.py`）+ 本地渲染闭环**，确保多部影片互不干扰、角色一致不跳戏、零包外扣费。

---

## 1. 标准视频项目目录结构（强约束）

**严禁将任何特定影片的物料（`storyboard.json`、`budget.json`、`preview.html`、`jobs.json`、`assets/`、`output/`）写入 Skill 目录或公共脚本目录。**

每部影片必须独立存放在导演指定的 `<video_project_dir>` 中：

```text
<video_project_dir>/
├── storyboard.json          # 本片唯一数据源（规格、视觉圣经、角色锚点、分镜、音轨）
├── budget.json              # 本片 Google 额度配置与消耗台账（严禁含明文 API Key）
├── preview.html             # 本地审片看板（由 build_preview.py 自动生成）
├── jobs.json                # 可选：produce.py 批量并发任务清单
├── assets/
│   ├── refs/                # 角色定妆照 / 道具 / 画风参考图（供 Omni 最多 6 图锁一致性）
│   ├── images/              # 关键帧底图：shot_01.png, shot_02.png ...
│   ├── videos/              # 动态视频片段：shot_01.mp4, shot_02.mp4 ...
│   └── audio/               # 外挂音轨：bgm.wav(mp3), vo_XX.wav, sfx_XX.wav
└── output/                  # 渲染成片：v1.mp4, v2.mp4 ...（版本号自动递增）
```

所有脚本位于本技能目录的 `scripts/` 下（记作 `<skill_dir>/scripts/`），统一通过 `--project-dir <video_project_dir>` 操作目标项目：
- 初始化项目目录：`python3 <skill_dir>/scripts/init_project.py --dir <video_project_dir> --name <project_name> --resolution 1920x1080 --fps 24`
- 刷新审片看板：`python3 <skill_dir>/scripts/build_preview.py --project-dir <video_project_dir>`
- 额度预检与记账：`python3 <skill_dir>/scripts/quota_guard.py --project-dir <video_project_dir> <status|check|record|sync>`
- 源视频预处理：`python3 <skill_dir>/scripts/prep_video.py <src.mp4> --duration 10 --resolution 1280x720 --fps 24 [--strip-audio] -o <dst.mp4>`
- Tier 2 云端生产：`python3 <skill_dir>/scripts/produce.py --project-dir <video_project_dir> (--type ... | --batch jobs.json --concurrency 3) [--dry-run]`
- 本地渲染成片：`python3 <skill_dir>/scripts/render.py --project-dir <video_project_dir>`

---

## 2. Google 全家桶双轨成本分层与最新模型矩阵

严格遵循「**Tier 0 本地零成本 → Tier 1 Ultra 订阅包内积分 → Tier 2 每月 \$40 开发者赠金**」，**不引入第三方厂商**：

| 层级 | 对应工具 / 模型 | 适用环节与核心能力 | 费用归属 |
| :--- | :--- | :--- | :--- |
| **Tier 0（本地零成本）** | Antigravity + 本地 FFmpeg（`build_preview.py` / `prep_video.py` / `render.py`） | 剧本分镜、审片看板、源视频规整、裁剪/转场/混音/递增版本导出 | 0 外部费用 |
| **Tier 1（Ultra 积分）** | Google Flow（Veo / Imagen / Whisk）、Gemini 网页端、内置生图 | **仅限消费级界面（API 不可用）**；前期 ≤6 镜灵感试错与手动抽卡 | `google_ultra_credits` |
| **Tier 2 · 底图** | `gemini-nano-banana-3`（经 `produce.py` / `gemini-api image`） | 2K–8K 角色定妆照与关键帧、原生透明背景、硬遮罩局部重绘、超分 | `google_monthly_usd`（月上限 \$40） |
| **Tier 2 · 视频** | `gemini-omni-1.2-flash`（经 `produce.py` / `gemini-api video`） | `360p` 试拍 → `1080p/4K` 终版、**最多 6 参考图锁角色**、首尾帧插值（3–10s）、续写（累计 30s）、`--previous-interaction-id` 多轮微调 | `google_monthly_usd`（月上限 \$40） |
| **Tier 2 · 音频** | `gemini-3.8-flash-tts` + `lyria-3.5`（经 `produce.py` / `gemini-api tts\|music`） | 24kHz 多说话人对话与音色复刻（VO）+ 44.1kHz 立体声情绪配乐（BGM） | `google_monthly_usd`（月上限 \$40） |

---

## 3. 额度查询与超额主动中断协议（Budget Guard · 强制）

**核心原则：凡可能消耗 Ultra 积分或每月 \$40 赠金以外的真实金额（触发信用卡扣款）或无法确认仍在包内免费额度内的操作，必须立马阻断（Hard Stop）并给予明确警告。**

### 3.1 双轨查询与计费核验
- **Ultra 订阅积分（`google_ultra_credits`）**：
  - 仅消费级界面可用，无公开官方余额 API，严禁抓包；走 `mode: "ledger"` 台账管理，开片前与阶段节点请导演核对 Flow 页面积分并 `sync`。
- **每月 \$40 开发者赠金（`google_monthly_usd`）**：
  - 默认 `monthly_allowance: 40.0`、`budget_limit: 40.0`，**只计入 `Google Developer Program premium benefit` 月度赠金，绝不将 \$300 GCP 新手试用赠金计入可用余额**。
  - 执行 Tier 2 API 前，必须先运行 `gemini-api whoami` 确认生效 Key 来源（防止旧环境变量静默覆盖 keychain 扣错结算项目），并由导演在 AI Studio / GCP 结算页确认绑定项目享有 \$40 符合条件的赠金。
  - 推荐在 AI Studio 开启「预付费 + 关闭自动充值」，形成信用卡物理级硬锁。

### 3.2 主动中断（Hard Stop）触发条件与动作
只要出现以下任一情况，**必须立即阻断**后续所有计费调用：
1. `quota_guard.py check` 返回非零退出码（`2` = 超出包内额度/预算不足，`3` = 官方账单查询失败或未配置导致无法确认余额）。
2. 调用 Google API 返回 `429 Quota Exceeded`、`RESOURCE_EXHAUSTED` 或账单超限错误（报错必须经 `sanitize_error()` 脱敏后输出）。
3. 本次任务预估消耗会使 `google_monthly_usd` 超过当月 \$40 赠金上限或触发信用卡包外扣费。

**阻断后必须执行**：
1. 立即停止后续生成步骤，完整保留 `<video_project_dir>` 内已完成素材与进度。
2. 向导演输出简洁的**熔断警告报告**：已消耗额度、当前剩余包内余额、本次超出缺口。
3. 给出零扣费降级建议（降 360p 试拍、切回 Tier 1 Ultra 积分、精简镜头数、改静态底图 + FFmpeg 动效，或等待下月 \$40 赠金刷新）。
4. **未经导演明确批准，严禁绕过 `quota_guard.py` 或继续发起任何计费调用。**

---

## 4. 通用分阶段制片 SOP

### Phase 0：环境与鉴权预检
- 检查本地 `ffmpeg`、`ffprobe` 与 `gemini-api` CLI 是否可用。
- 若计划使用 Tier 2 API，运行 `gemini-api whoami` 核验当前生效 Key 来源及项目归属，并先用 `--dry-run` 离线确认请求体无误。

### Phase 1：立项、确认项目目录与分镜编排
**在写入任何特定影片物料前，必须先与导演确认：**
1. **视频项目目录（`<video_project_dir>`）与项目名称（`<project_name>`）**。
2. **核心规格**：题材/情绪、目标总时长、镜头数、画幅（默认 `1920x1080`）与帧率（默认 `24fps`）。
3. **当前额度校准**：同步 `google_ultra_credits` 剩余积分与 `google_monthly_usd` 本月剩余金额。

确认后运行 `init_project.py` 初始化独立目录，写入 `storyboard.json`（视觉圣经 `style_guide`、角色锚点 `characters`、分镜 `shots` 与音轨骨架 `audio_tracks`），运行 `build_preview.py` 生成审片看板并同步 `budget.json`。

### Phase 2：关键帧底图与角色锚点制作
- 小批量（≤ 6 镜）优先走 Tier 1（内置生图 / Flow 网页端花 Ultra 积分）；批量自动化或需透明通道/硬遮罩局部重绘时，通过 `produce.py --type image`（`gemini-nano-banana-3`）生成，角色定妆照归档至 `assets/refs/`，分镜底图归档至 `assets/images/shot_XX.png`。
- 英文 `image_prompt` 结构：`[Shot Size & Composition] + [Character/Subject Anchor] + [Action & Expression] + [Environment & Lighting] + [Style Guide Suffix]`。
- 完成后刷新 `preview.html` 供导演审定。

### Phase 3：动态视频生成、预处理与续写
- 优先使用 Tier 1 Ultra 积分；需批量并发、**6 参考图锁角色**、首尾帧插值或 30s 续写时，走 `produce.py --type video` 或 `--batch jobs.json --concurrency 3`（`gemini-omni-1.2-flash`），坚持**先 `360p` 试拍、导演确认后再升 `1080p/4K`**，局部微调优先传 `--previous-interaction-id`。
- **已有视频编辑/续写必做预处理**：先用 `prep_video.py` 规整到 `<=10s / 720p / 24fps`；**若需模型从零重做全套音效/配音，必须加 `--strip-audio` 剥离原音轨**（否则 Omni 会尽量保留原声）。
- 视频归档至 `assets/videos/shot_XX.mp4`，自动记账并刷新 `preview.html`。

### Phase 4：音频对齐（BGM / VO / SFX）
- 多角色旁白对话走 `produce.py --type tts`（`gemini-3.8-flash-tts`，支持 `--multi-speaker`）；情绪配乐走 `produce.py --type music`（`lyria-3.5`，44.1kHz 立体声）；归档至 `assets/audio/`。
- 在 `storyboard.json` 配置 `start`、`duration`、`volume_db`、`fade_in`、`fade_out`（有人声旁白时 BGM 建议 `-14` ~ `-18 dB`；纯音乐建议 `-6` ~ `-10 dB`；保留某镜原声时设 `mute_original: false`）。

### Phase 5：本地 FFmpeg 渲染与局部返工闭环
1. 运行 `python3 scripts/render.py --project-dir <video_project_dir>` 导出递增版本（`output/v1.mp4`, `v2.mp4`…）。
2. **局部返工**：只改 `storyboard.json` 对应镜头或用 `--previous-interaction-id` 微调单镜 → 刷新 `preview.html` → 重新渲染新版本对比，不动其他已确认镜头。

---

## 5. 交付前自检
- [ ] 所有物料均隔离在 `<video_project_dir>` 内，Skill 目录保持纯净。
- [ ] `gemini-api whoami` 确认计费归属正确，`budget.json` 不含明文 API Key。
- [ ] `quota_guard.py --project-dir <dir> status` 已更新最新消耗记录，未触发任何包外信用卡扣费。
- [ ] 需重做音效的编辑视频已走 `prep_video.py --strip-audio` 预处理。
- [ ] `storyboard.json` 与 `preview.html` 已同步，无缺失素材。
- [ ] 最新 `output/vN.mp4` 编码为 H.264 (`yuv420p`) + AAC + `-movflags +faststart`，时长、转场与音画同步无异常。
