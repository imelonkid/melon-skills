"""初始化标准 AI 视频项目目录结构（写入文件：需显式传入 --dir 与 --name）。"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def build_storyboard_template(project_name: str, resolution: str, fps: int) -> dict:
    return {
        "project": project_name,
        "fps": fps,
        "resolution": resolution,
        "style_guide": {
            "visual_style": "",
            "color_palette": "",
            "lighting": "",
            "prompt_suffix": "",
        },
        "characters": [],
        "shots": [],
        "audio_tracks": [],
    }


def build_budget_template(project_name: str, billing_month: str) -> dict:
    return {
        "project": project_name,
        "billing_month": billing_month,
        "hard_stop": True,
        "warn_threshold_pct": 80,
        "accounts": [
            {
                "id": "google_ultra_credits",
                "name": "Google AI Ultra 订阅积分（Flow / Gemini）",
                "unit": "credits",
                "mode": "ledger",
                "budget_limit": 500,
                "initial_balance": 25000,
                "spent_in_project": 0,
                "notes": "Google 消费级订阅暂无公开余额 API，开片前与阶段节点请用 sync 命令校准。",
            },
            {
                "id": "google_monthly_usd",
                "name": "Google Cloud 每月赠送美元账户（Vertex AI / Gemini API / Cloud TTS）",
                "unit": "usd",
                "mode": "ledger",
                "monthly_allowance": 40.0,
                "budget_limit": 40.0,
                "initial_balance": 40.0,
                "spent_in_project": 0.0,
                "gcp_billing_bq_table": "",
                "notes": "默认按每月 $40 赠金上限硬熔断；如已开启 GCP BigQuery Billing Export，可将 mode 改为 gcp_bigquery 并填入表名。",
            },
        ],
        "ledger": [],
    }


def init_project(project_dir: Path, project_name: str, resolution: str, fps: int, force: bool = False) -> None:
    for sub in ("assets/refs", "assets/images", "assets/videos", "assets/audio", "output"):
        (project_dir / sub).mkdir(parents=True, exist_ok=True)

    sb_path = project_dir / "storyboard.json"
    bg_path = project_dir / "budget.json"
    month = datetime.now(timezone.utc).strftime("%Y-%m")

    if force or not sb_path.exists():
        sb_path.write_text(
            json.dumps(build_storyboard_template(project_name, resolution, fps), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    if force or not bg_path.exists():
        bg_path.write_text(
            json.dumps(build_budget_template(project_name, month), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    print(f"Initialized video project '{project_name}' -> {project_dir.resolve()}")


def main() -> None:
    parser = argparse.ArgumentParser(description="初始化标准 AI 视频项目目录结构")
    parser.add_argument("--dir", required=True, help="目标视频项目目录路径")
    parser.add_argument("--name", required=True, help="视频项目名称")
    parser.add_argument("--resolution", default="1920x1080", help="分辨率（默认 1920x1080）")
    parser.add_argument("--fps", type=int, default=24, help="帧率（默认 24）")
    parser.add_argument("--force", action="store_true", help="覆盖已存在的 storyboard.json / budget.json")
    args = parser.parse_args()
    init_project(Path(args.dir), args.name, args.resolution, args.fps, args.force)


if __name__ == "__main__":
    main()
