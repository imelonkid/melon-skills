#!/usr/bin/env python3
"""通过当前用户的 agy 委派一次任务。默认只读，--edit 路径明确请求编辑。"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import queue
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time


STAGE_MODELS = {
    "design": "gemini-4-neon-high",
    "architecture": "gemini-4-carbon-high",
    "implement": "gemini-4-neon-medium",
    "complex": "gemini-4-neon-high",
    "rework": "gemini-4-neon-high",
    "escalate": "gemini-4-carbon-high",
    "review": "gemini-4-neon-high",
    "maintenance": "gemini-4-hydrogen-medium",
    "swarm": "gemini-pro-orchestrator-neon",
}
SWARM_MODELS = frozenset({"gemini-pro-orchestrator-neon", "gemini-pro-orchestrator"})
READ_ONLY_STAGES = frozenset({"design", "architecture", "escalate", "review"})
EDIT_REQUIRED_STAGES = frozenset({"implement", "complex", "rework", "swarm"})


def emit(event, **fields):
    print(json.dumps(dict(event=event, **fields), ensure_ascii=False), flush=True)


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cwd", required=True, type=Path, help="目标项目目录")
    parser.add_argument("--conversation", help="要追加的原会话 ID")
    parser.add_argument("--stage", choices=tuple(STAGE_MODELS), help="任务阶段预设模型与权限")
    parser.add_argument("--model", help="显式指定模型 slug，优先于 --stage 预设")
    parser.add_argument("--timeout", type=int, default=180, help="单轮超时秒数")
    parser.add_argument("--edit", type=Path, action="append", default=[],
                        help="仅在已授权时列出允许编辑的相对路径，可重复")
    parser.add_argument("--require-tool", action="append", default=[],
                        help="必须成功执行的工具名，可重复")
    parser.add_argument("--require-read", type=Path, action="append", default=[],
                        help="必须通过 read_file 读取的相对路径，可重复")
    args = parser.parse_args()
    args.cwd = args.cwd.expanduser().resolve()
    if not args.cwd.is_dir() or args.timeout < 1:
        parser.error("请选择已有工作目录，超时秒数必须为正整数")
    if args.conversation is not None and (not args.conversation.strip() or args.conversation.startswith("-")):
        parser.error("请提供上次记录的会话 ID")
    if args.model is not None:
        args.model = args.model.strip()
        if not args.model or args.model.startswith("-"):
            parser.error("请提供有效的模型标识")
    if args.stage in READ_ONLY_STAGES and args.edit:
        parser.error(f"阶段 {args.stage} 为只读阶段，禁止使用 --edit")
    if args.stage in EDIT_REQUIRED_STAGES and not args.edit:
        parser.error(f"阶段 {args.stage} 必须通过 --edit 显式指定允许编辑的相对路径")
    args.requested_model = args.model or (STAGE_MODELS[args.stage] if args.stage else None)
    if args.stage == "swarm" and args.requested_model not in SWARM_MODELS:
        parser.error("阶段 swarm 仅允许模型 gemini-pro-orchestrator-neon 或 gemini-pro-orchestrator")
    for path in args.edit + args.require_read:
        target = (args.cwd / path).resolve()
        if path.is_absolute() or args.cwd not in target.parents:
            parser.error("--edit 和 --require-read 必须指定项目内的相对路径")
    if args.stage == "swarm":
        edit_targets = [(args.cwd / path).resolve() for path in args.edit]
        if len(edit_targets) < 2:
            parser.error("阶段 swarm 至少需要两个不同且不嵌套的 --edit 文件")
        if any(target.is_dir() for target in edit_targets):
            parser.error("阶段 swarm 的 --edit 必须指定文件而非目录")
        for idx, first in enumerate(edit_targets):
            for second in edit_targets[idx + 1:]:
                if first == second or first in second.parents or second in first.parents:
                    parser.error("阶段 swarm 的 --edit 文件必须互不相同且互不嵌套")
    task = sys.stdin.read().strip()
    if not task:
        parser.error("请从标准输入提供本次任务")
    scope = "本次只读。不要修改文件、创建计划文件或改变外部状态。"
    if args.edit:
        scope = "只允许编辑以下项目相对路径，保留已有改动：" + json.dumps(
            [str(p) for p in args.edit], ensure_ascii=False)
    if args.stage == "swarm":
        delegation = (
            "本次允许一层原生 swarm 并行派发（使用原生 swarm 工具，action=add），"
            "至少派发两名不同非空 name 的 worker 分别负责不同授权文件；"
            "action=add 成功仅代表已派发待复核；"
            "禁止递归委派，且必须将允许编辑范围与全部安全约束传递给每名 worker。"
        )
    else:
        delegation = "直接执行本次委派，禁止再委派或调用其他代理。"
    args.prompt = (
        delegation + scope +
        "不要读取凭据或无关数据，不要提交、推送、发布或修改授权配置。"
        "按证据回答，明确未执行或受阻部分，不输出秘密。\n\n" + task)
    return args


class Turn:
    def __init__(self, args):
        self.args = args
        self.cid = None
        self.model = None
        self.completed = set()
        self.swarm_dispatch_steps = set()
        self.swarm_dispatch_names = set()
        self.unread = {(args.cwd / path).resolve() for path in args.require_read}
        self.problems = []
        self.result = None
        self.diagnostics = set()
        self.models = set()

    def consume(self, line):
        # 某些版本会把启动日志混入输出。不要转发原始参数、工具输出或登录链接。
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            if line.lstrip().startswith("{"):
                self.problems.append("事件 JSON 不完整")
            if "authentication required" in line.lower():
                self.diagnostics.add("agy 请求登录")
            return
        if not isinstance(item, dict):
            return
        event = item.get("event")
        if self.result is not None and event in ("init", "step_update", "result"):
            raise ValueError("单轮委派在最终结果之后收到额外步骤或结果")
        if self.cid and item.get("conversation_id", self.cid) != self.cid:
            raise ValueError("事件不属于本次会话")
        if event == "init":
            init_data = item["init"]
            cid = item.get("conversation_id")
            cwd = init_data["cwd"]
            if not cid or self.cid or (self.args.conversation and self.args.conversation != cid):
                raise ValueError("会话 ID 缺失、重复或与指定会话不符")
            if not cwd or Path(cwd).resolve() != self.args.cwd:
                raise ValueError("实际工作目录与目标项目不符")
            raw_model = init_data.get("model")
            actual_model = raw_model.strip() if isinstance(raw_model, str) and raw_model.strip() else None
            if self.args.requested_model:
                if not actual_model:
                    raise ValueError("init 事件缺少实际模型信息")
                if actual_model != self.args.requested_model:
                    raise ValueError(f"实际模型 {actual_model} 与请求模型 {self.args.requested_model} 不符")
            self.cid = cid
            self.model = actual_model
            emit("init", conversation_id=cid, cwd=cwd, stage=self.args.stage,
                 requested_model=self.args.requested_model, model=self.model)
        elif event == "step_update":
            step = item["step_update"]
            if not self.cid or step.get("conversation_id", self.cid) != self.cid:
                raise ValueError("步骤不属于本次会话")
            state = step.get("state")
            tool = step.get("tool_name")
            raw_info = step.get("tool_info")
            info = raw_info if isinstance(raw_info, dict) else {}
            if state in ("ERROR", "FAILED", "DENIED", "CANCELLED") or step.get("error") or info.get("error"):
                self.problems.append(f"步骤失败 {tool or step.get('step_type')}")
                return
            if tool and state == "DONE":
                self.completed.add(tool)
                if tool == "swarm":
                    step_index = step.get("step_index")
                    params = info.get("parameters")
                    action = params.get("action") if isinstance(params, dict) else None
                    raw_name = params.get("name") if isinstance(params, dict) else None
                    name = raw_name.strip() if isinstance(raw_name, str) else ""
                    if (
                        isinstance(step_index, int)
                        and not isinstance(step_index, bool)
                        and action == "add"
                        and name
                        and step_index not in self.swarm_dispatch_steps
                        and name not in self.swarm_dispatch_names
                    ):
                        self.swarm_dispatch_steps.add(step_index)
                        self.swarm_dispatch_names.add(name)
            if tool or state == "DONE":
                data = dict(step=step.get("step_index"), kind=step.get("step_type"), state=state)
                if tool:
                    data["tool"] = tool
                if tool == "read_file":
                    params = info.get("parameters")
                    path = params.get("Path") if isinstance(params, dict) else None
                    if isinstance(path, str) and path:
                        resolved = (self.args.cwd / path).resolve()
                        if state == "DONE":
                            self.unread.discard(resolved)
                        data["file"] = (str(resolved.relative_to(self.args.cwd))
                                        if self.args.cwd in resolved.parents else "项目外文件")
                emit("step_update", **data)
        elif event == "result":
            result = item["result"]
            if not self.cid and result.get("status") == "ERROR":
                # CLI 恢复历史失败时只返回 result。保留失败状态，不接纳未核验的回答。
                error = str(result.get("error", "")).lower()
                if self.args.conversation and "conversation" in error and "not found" in error:
                    self.problems.append("找不到指定的历史会话，未自动改用其他会话")
                else:
                    self.problems.append("agy 在建立会话前失败")
                self.result = {"status": "ERROR", "duration_seconds": result.get("duration_seconds")}
                return
            if not self.cid or self.cid != result.get("conversation_id"):
                raise ValueError("最终结果未匹配到唯一会话")
            self.result = result
        elif event == "error":
            self.problems.append("agy 返回错误事件")

    def finish(self, code):
        result = self.result or {}
        if code:
            self.problems.append(f"agy 退出码 {code}")
        if not self.result:
            self.problems.append("未收到最终 result")
        elif result.get("status") != "SUCCESS":
            self.problems.append("最终状态未成功")
        if result.get("denied_actions"):
            self.problems.append("存在被拒绝的操作")
        if result.get("error") or result.get("errors"):
            self.problems.append("最终结果包含错误")
        response = result.get("response")
        if result.get("status") == "SUCCESS" and (not isinstance(response, str) or not response.strip()):
            self.problems.append("最终回答为空")
        missing = sorted(set(self.args.require_tool) - self.completed)
        if missing:
            self.problems.append("未完成指定工具调用 " + ", ".join(missing))
        if self.args.stage == "swarm" and len(self.swarm_dispatch_steps) < 2:
            self.problems.append(
                "阶段 swarm 缺少并行派发证据（仅代表已派发待复核，需至少 2 个不同 step_index 且不同非空 name 的"
                f" swarm action=add DONE，实际 {len(self.swarm_dispatch_steps)}）"
            )
        for path in sorted(self.unread):
            self.problems.append(f"缺少读取记录 {path.relative_to(self.args.cwd)}")
        metadata = {"selected_model": next(iter(self.models))} if len(self.models) == 1 else {}
        # 只取最终汇总，避免重复累计 step_update 的计数。
        usage = result.get("usage")
        if isinstance(usage, dict):
            counts = {k: usage[k] for k in ("input_tokens", "output_tokens", "thinking_tokens",
                                            "cache_read_tokens", "total_tokens")
                      if type(usage.get(k)) is int and usage[k] >= 0}
            if counts:
                metadata["usage"] = counts
        emit("result", **metadata, conversation_id=self.cid, stage=self.args.stage,
             requested_model=self.args.requested_model, model=self.model,
             status=result.get("status"), exit_code=code,
             duration_seconds=result.get("duration_seconds"), tools=sorted(self.completed),
             outcome="未完成" if self.problems else "待复核", problems=self.problems,
             warnings=sorted(self.diagnostics), response=response if isinstance(response, str) else "")
        return int(bool(self.problems))


def terminate_process_group(proc):
    if proc.poll() is not None:
        return
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        proc.wait()
        return
    try:
        proc.wait(timeout=3)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait()


def run(args):
    agy = shutil.which("agy") or str(Path.home() / ".local/bin/agy")
    command = [agy, "--mode", "accept-edits" if args.edit else "plan",
               "--output-format", "stream-json", "--print-timeout", f"{args.timeout}s"]
    if args.requested_model:
        command.extend(["--model", args.requested_model])
    if args.conversation:
        command.extend(["--conversation", args.conversation])
    turn = Turn(args)
    with tempfile.TemporaryDirectory(prefix="agy-delegate-") as temp:
        log = Path(temp) / "cli.log"
        command.extend(["--log-file", str(log), "-p", args.prompt])
        errors = Path(temp) / "stderr"
        with errors.open("wb") as err:
            proc = subprocess.Popen(command, cwd=args.cwd, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=err,
                                    text=True, encoding="utf-8", errors="replace", start_new_session=True)
        lines = queue.Queue(maxsize=128)

        def read_stream():
            with proc.stdout:
                for line in proc.stdout:
                    lines.put(line)
            lines.put(None)

        threading.Thread(target=read_stream, daemon=True).start()
        # 包括首次启动、认证等待及最后的退出过程，避免只依赖模型执行超时。
        deadline = time.monotonic() + args.timeout + 10
        try:
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise queue.Empty
                line = lines.get(timeout=remaining)
                if line is None:
                    break
                turn.consume(line)
            proc.wait(timeout=max(0, deadline - time.monotonic()))
        except (queue.Empty, subprocess.TimeoutExpired):
            turn.problems.append("超时，需核对已发生的操作")
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            turn.problems.append(str(e) if isinstance(e, ValueError) else "事件格式异常")
        finally:
            terminate_process_group(proc)
        with errors.open(encoding="utf-8", errors="replace") as stream:
            for line in stream:
                if "operation not permitted" in line.lower():
                    turn.diagnostics.add("宿主限制了本地操作")
                if "authentication required" in line.lower():
                    turn.diagnostics.add("agy 请求登录")
        if log.is_file():
            with log.open(encoding="utf-8", errors="replace") as stream:
                for line in stream:
                    # AGY 1.6.0 的 stream-json 没有模型名。只保留本轮明确送往后端的选择。
                    match = re.search(
                        r'(?:^|\] )Propagating selected model override to backend: label="([A-Za-z0-9][A-Za-z0-9 ._()+-]{0,79})"\s*$',
                        line,
                    )
                    if match:
                        turn.models.add(match[1])
                    if "Failed to save message" in line or "failed to create persistent trajectory" in line:
                        turn.diagnostics.add("会话历史保存异常，追加前请核实能否恢复")
    return turn.finish(proc.returncode)


if __name__ == "__main__":
    try:
        sys.exit(run(arguments()))
    except OSError as exc:
        emit("error", message=f"启动或读取 agy 失败，请检查 CLI 和目录权限 ({exc.strerror})")
        sys.exit(2)
