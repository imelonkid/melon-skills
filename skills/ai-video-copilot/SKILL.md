---
name: ai-video-copilot
description: 基于 Google 全家桶（Antigravity + Google AI Ultra + Google Cloud 每月 $40 赠金 + 本地 FFmpeg）的通用 AI 影片生产工作流，内置独立视频项目目录规范、成本分层与超额主动熔断机制。适用于制作任意题材的 AI 短片、宣传片、动画或分镜样片；当用户要策划剧本分镜、在 Google 生态内生图/生视频/配音、查询并控制 Ultra 订阅积分或每月 $40 美元赠金余额、或在超额时主动中断任务时触发。不用于产品 Hero 宣传页维护（改用 hero-pages）或纯阿里云 OSS 权限配置（改用 aliyun-oss-tools）。
---

# ai-video-copilot（Google 全家桶通用 AI 制片 Skill）

> [!IMPORTANT]
> **最高优先级红线（始终生效）**：
> 1. **严禁包外扣费（守住信用卡）**：仅允许在 Google AI Ultra 订阅积分与每月 \$40 云端赠金包内消耗；Ultra 积分仅限网页端/客户端/内置生图，API 无法扣除；凡可能产生包外金额或无法确认余额的操作，必须立马阻断并警告。
> 2. **物料彻底隔离**：严禁将任何特定影片的物料写入 Skill 目录或公共脚本目录。

以「用户当导演把关，Agent 当技术制片兼剪辑师」的 Copilot 模式，完全基于 **Google 全家桶 + 本地 FFmpeg** 生产任意题材的 AI 影片。通过**Skill 与影片物料彻底解耦 + 标准项目目录结构 + 视觉圣经 + 预算守卫熔断**，确保多部影片互不干扰、成片质量可控、每月 \$40 赠金与 Ultra 积分不超支。

---

## 1. 标准视频项目目录结构（强约束）

**严禁将任何特定影片的物料（`storyboard.json`、`budget.json`、`preview.html`、`assets/`、`output/`）写入 Skill 目录或公共脚本目录。**

每部影片必须独立存放在导演指定的 `<video_project_dir>` 中（例如 `projects/<project_slug>/` 或导演指定的任意路径）：

```text
<video_project_dir>/
├── storyboard.json          # 本片唯一数据源（规格、视觉圣经、角色锚点、分镜、音轨）
├── budget.json              # 本片 Google 额度配置与消耗台账（不含明文 API Key）
├── preview.html             # 本地审片看板（由 build_preview.py 自动生成）
├── assets/
│   ├── images/              # 关键帧底图：shot_01.png, shot_02.png ...
│   ├── videos/              # 动态视频片段：shot_01.mp4, shot_02.mp4 ...
│   └── audio/               # 外挂音轨：bgm.mp3, vo_XX.wav, sfx_XX.wav
└── output/                  # 渲染成片：v1.mp4, v2.mp4 ...（版本号自动递增）
```

所有脚本位于本技能目录的 `scripts/` 下（记作 `<skill_dir>/scripts/`），统一通过 `--project-dir <video_project_dir>` 操作目标项目：
- 初始化项目目录：`python3 <skill_dir>/scripts/init_project.py --dir <video_project_dir> --name <project_name> --resolution 1920x1080 --fps 24`
- 刷新审片看板：`python3 <skill_dir>/scripts/build_preview.py --project-dir <video_project_dir>`
- 额度预检与记账：`python3 <skill_dir>/scripts/quota_guard.py --project-dir <video_project_dir> <status|check|record|sync>`
- 本地渲染成片：`python3 <skill_dir>/scripts/render.py --project-dir <video_project_dir>`

---

## 2. Google 全家桶成本分层策略

严格遵循“先免费/本地 → 再 Ultra 订阅积分 → 最后动用每月 \$40 云端赠金”，**不引入第三方厂商**：

| 层级 | 对应 Google 生态工具 | 适用环节 | 费用归属 |
| :--- | :--- | :--- | :--- |
| **Tier 0（本地零成本）** | Antigravity 对话 + 本地 `build_preview.py` & `render.py`（FFmpeg） | 剧本、分镜编排、审片看板、裁剪/转场/混音/成片导出 | 0 外部费用 |
| **Tier 1（Ultra 订阅包内）** | 内置生图、Google Flow（Veo / Imagen / Whisk）、Gemini 网页端 | 关键帧底图、动态视频生成（坚持**先低清试错，满意后升 1080p**） | `google_ultra_credits` |
| **Tier 2（每月 \$40 赠金）** | Google Cloud（Vertex AI Imagen / Veo、Gemini API、Cloud TTS） | 批量自动化出图/视频、精准旁白配音（VO） | `google_monthly_usd`（月上限 \$40） |

---

## 3. 额度查询与超额主动中断协议（Budget Guard · 强制）

**核心原则：凡涉及消耗 `google_ultra_credits` 或 `google_monthly_usd` 的操作，必须「先查余额 → 过预检 → 再执行 → 后记账」；任何超额或无法确认余额的情况必须主动中断。**

### 3.1 双轨查询机制（`<video_project_dir>/budget.json` + `scripts/quota_guard.py`）
- **Ultra 订阅积分（`google_ultra_credits`）**：
  - Google 消费级订阅暂无公开官方余额 API，严禁抓包或爬非公开接口。
  - 走 `mode: "ledger"` 台账管理；开片前与关键阶段请导演核对 Flow 页面积分，运行：
    `python3 scripts/quota_guard.py --project-dir <dir> sync --account google_ultra_credits --remaining <剩余积分>`
- **每月 \$40 赠送美元账户（`google_monthly_usd`）**：
  - 默认 `monthly_allowance: 40.0`、`budget_limit: 40.0`，按 `billing_month` 追踪当月消耗。
  - **官方查询模式（`mode: "gcp_bigquery"`）**：已开启 GCP Cloud Billing Export 到 BigQuery 时，填入 `gcp_billing_bq_table`，通过官方 `bq` CLI 查询当月实耗。
  - **轻量台账模式（`mode: "ledger"`）**：未开 BigQuery Export 时使用本地台账记账，并随时按 GCP Billing 控制台余额 `sync` 校准。

### 3.2 主动中断（Hard Stop）触发条件与动作
只要出现以下任一情况，**必须立即中断**后续生图、生视频或配音任务：
1. `quota_guard.py check` 返回非零退出码（`2` = 预算/余额不足，`3` = 官方账单查询失败或未配置导致无法确认余额）。
2. 调用 Google API 返回 `429 Quota Exceeded`、`RESOURCE_EXHAUSTED` 或账单超限错误。
3. 本次任务预估消耗会使 `google_monthly_usd` 超过当月 \$40 赠金上限，或超过 `google_ultra_credits` 剩余积分。

**中断后必须执行**：
1. 立即停止后续生成步骤，保留 `<video_project_dir>` 内已完成素材与进度。
2. 向导演输出简洁的**熔断报告**：已消耗额度、当前剩余余额、本次缺口估算。
3. 给出降级/续跑建议（如：切回 Tier 1 Ultra 积分、先低清试错、精简镜头数、改静态底图 + FFmpeg 动效，或等待下月 \$40 赠金刷新 / 导演明确批准追加预算）。
4. **未经导演明确批准，严禁绕过 `quota_guard.py` 或继续发起任何计费调用。**

---

## 4. 通用分阶段制片 SOP

### Phase 0：环境预检
- 检查本地 `ffmpeg` 与 `ffprobe` 是否可用。

### Phase 1：立项、确认项目目录与分镜编排
**在写入任何特定影片物料前，必须先与导演确认：**
1. **视频项目目录（`<video_project_dir>`）与项目名称（`<project_name>`）**。
2. **核心规格**：题材/情绪、目标总时长、镜头数、画幅（默认 `1920x1080`）与帧率（默认 `24fps`）。
3. **当前额度校准**：同步 `google_ultra_credits` 剩余积分与 `google_monthly_usd` 本月剩余金额。

确认后执行：
- 运行 `python3 scripts/init_project.py --dir <video_project_dir> --name <project_name>` 初始化独立目录。
- 在 `<video_project_dir>/storyboard.json` 中写入**视觉圣经（`style_guide`）**、**角色/核心道具锚点（`characters`）**、**分镜（`shots`）**与**音轨骨架（`audio_tracks`）**。
- 运行 `python3 scripts/build_preview.py --project-dir <video_project_dir>` 生成审片看板，并将最新余额同步写入 `<video_project_dir>/budget.json`。

### Phase 2：关键帧底图制作与审片
- 消耗外部额度前先跑 `quota_guard.py --project-dir <dir> check`。
- 英文 `image_prompt` 结构：`[Shot Size & Composition] + [Character/Subject Anchor] + [Action & Expression] + [Environment & Lighting] + [Style Guide Suffix]`。
- 小批量（≤ 6 镜）优先用内置生图；大批量或强一致性使用 Google Flow / Gemini / Vertex AI Imagen，底图归档至 `<video_project_dir>/assets/images/shot_XX.png`。
- 完成后记录消耗并刷新 `<video_project_dir>/preview.html` 供导演审定。

### Phase 3：动态视频生成（I2V / T2V）与归档
- 生成前先跑 `quota_guard.py --project-dir <dir> check`；遵循**先低清试错、确认后升 1080p**。
- **I2V 提示词规范**：底图已锁定静态外观，不重复冗长外观描述，聚焦「主体动作 + 运镜（`slow dolly in` / `pan` / `tracking`）+ 环境微动态与物理规律」，单 5 秒镜头只安排 1–2 个清晰动作。
- 视频归档至 `<video_project_dir>/assets/videos/shot_XX.mp4`，记录消耗，刷新 `preview.html`。

### Phase 4：音频对齐（BGM / VO / SFX）
- 配乐、旁白（可用 Google Cloud TTS，走 `google_monthly_usd` 并先预检）、音效归档至 `<video_project_dir>/assets/audio/`。
- 在 `storyboard.json` 中配置 `start`、`duration`、`volume_db`、`fade_in`、`fade_out`（有人声旁白时 BGM 建议 `-14` ~ `-18 dB`；纯音乐建议 `-6` ~ `-10 dB`；需保留某镜原声时设 `mute_original: false`）。
- 核对全片总时长 `∑(trim_end - trim_start) - ∑(转场时长)`，确保结尾淡出对齐。

### Phase 5：本地 FFmpeg 渲染与局部返工闭环
1. 运行 `python3 scripts/render.py --project-dir <video_project_dir>` 导出递增版本（`<video_project_dir>/output/v1.mp4`, `v2.mp4`…）。
2. **局部返工**：只改 `<video_project_dir>/storyboard.json` 对应镜头或替换单镜素材 → 刷新 `preview.html` → 重新渲染新版本对比，不动其他已确认镜头。

---

## 5. 交付前自检
- [ ] 所有物料均隔离在 `<video_project_dir>` 内，Skill 目录保持纯净。
- [ ] `quota_guard.py --project-dir <dir> status` 已更新最新消耗记录，本月 \$40 赠金与 Ultra 积分均未超限。
- [ ] `storyboard.json` 与 `preview.html` 已同步，无缺失素材。
- [ ] 最新 `output/vN.mp4` 渲染成功，编码为 H.264 (`yuv420p`) + AAC + `-movflags +faststart`，时长、转场与音画同步无异常。
