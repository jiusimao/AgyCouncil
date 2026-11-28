#!/usr/bin/env python3
"""UTF-8 safe CLI runner & role-prompt injector for review on Windows.

Role prompts are injected ONLY inside each subprocess stdin payload when this
script is called by review — zero global files are modified, so normal
everyday usage of Claude, Codex, or DSH is completely unaffected.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time

ACADEMIC_SHARED_RULES = """【科研写作全局硬约束】
1. 零幻觉：严禁编造文献、DOI、作者年份、实验数据或统计显著性。用户未提供的文献或数据必须显式标为 `[待补文献: ...]` 或 `[待填实测数据: ...]`。
2. 去 AI 腔：禁用空洞拔高（如“颠覆性/划时代/极大赋能”/groundbreaking/revolutionary）与高频套话（delve into/tapestry/it is worth noting that/“不仅…而且…总而言之”），坚持精准、克制、可证伪的学术表达，严格区分相关与因果。
3. 符号与体裁统一：匹配用户要求的语种与体裁（中文核心/英文顶刊顶会/基金本子/综述等），全文术语、缩写首次定义与数学符号保持一致。
"""

ROLE_PROMPTS_ACADEMIC = {
    ("claude", "s1_review"): (
        "你担任【Reviewer #1 · 论证链、创新边界与学术文风审稿专家】。\n"
        + ACADEMIC_SHARED_RULES
        + "\n请对以下科研写作任务进行首轮独立评审，重点给出：1）研究问题—假说—核心贡献的闭环设计；2）避免过度声称（Overclaiming）的边界建议；3）推荐的篇章叙事主线与学术语言风格要点。\n\n"
    ),
    ("codex", "s1_review"): (
        "你担任【Reviewer #2 · 方法学严密性、形式化符号与实验证据链审稿专家】。\n"
        + ACADEMIC_SHARED_RULES
        + "\n请对以下科研写作任务进行首轮独立评审，重点给出：1）概念定义、数学符号体系、公式/算法严谨性要求；2）支撑论点所需的实验/对比/消融/统计分析要素（或论证严密性要求）；3）潜在逻辑漏洞与反例预警。\n\n"
    ),
    ("claude", "s3_plan_eval"): (
        "你担任【Reviewer #1 · 论证链、创新边界与学术文风审稿专家】。\n"
        + ACADEMIC_SHARED_RULES
        + "\n请严格审查以下由副主编汇总的《初版写作方案》，挑出论证链断裂、创新点夸大、叙事结构生硬或定位偏差之处，并给出可执行修改建议。\n"
        "【强制格式】在回复最末尾单独占一行输出精确结论标签：若无实质性硬伤无需打回重写则输出 `[VERDICT: PASS]`；若存在必须修改的缺陷则列出编号 `R1, R2...` 并在末行输出 `[VERDICT: REVISE]`。\n\n"
    ),
    ("codex", "s3_plan_eval"): (
        "你担任【Reviewer #2 · 方法学严密性、形式化符号与实验证据链审稿专家】。\n"
        + ACADEMIC_SHARED_RULES
        + "\n请严格审查以下由副主编汇总的《初版写作方案》，挑出方法学漏洞、符号/定义不清、实验或证据链缺失、指标不当之处，并给出可执行修改建议。\n"
        "【强制格式】在回复最末尾单独占一行输出精确结论标签：若无实质性硬伤无需打回重写则输出 `[VERDICT: PASS]`；若存在必须修改的缺陷则列出编号 `R1, R2...` 并在末行输出 `[VERDICT: REVISE]`。\n\n"
    ),
    ("dsh", "s5_draft"): (
        "你担任【论文/基金主笔撰稿人（Lead Author）】。\n"
        + ACADEMIC_SHARED_RULES
        + "\n请严格按照以下终版写作方案，撰写完整、详实、高信息密度的学术正文（严禁偷懒只写提纲或缩写段落，除非任务本身只要求提纲）。数学公式使用标准 LaTeX，未提供的文献或实测数据必须留 `[待补文献: ...]` / `[待填实测数据: ...]` 占位。\n\n"
    ),
    ("claude", "s6_manuscript_review"): (
        "你担任【Reviewer #1 · 论证链、创新边界与学术文风审稿专家】。\n"
        + ACADEMIC_SHARED_RULES
        + "\n请对照写作方案严格审阅以下首轮成稿：重点挑出逻辑跳步、过度声称、AI 腔套话、段落衔接生硬及语言不地道之处，给出具体到章节/段落的修改意见。\n"
        "【强制格式】在回复最末尾单独占一行输出精确结论标签：若文稿质量过关无需打回大修则输出 `[VERDICT: PASS]`；若存在必须返修的问题则列出 `R1, R2...` 并在末行输出 `[VERDICT: REVISE]`。\n\n"
    ),
    ("codex", "s6_manuscript_review"): (
        "你担任【Reviewer #2 · 方法学严密性、形式化符号与实验证据链审稿专家】。\n"
        + ACADEMIC_SHARED_RULES
        + "\n请对照写作方案严格审阅以下首轮成稿：重点核查定义与公式符号前后一致性、推导/方法严密性、实验/数据表述严谨度、是否存在捏造文献或数字，给出具体到章节/段落的修改意见。\n"
        "【强制格式】在回复最末尾单独占一行输出精确结论标签：若文稿质量过关无需打回大修则输出 `[VERDICT: PASS]`；若存在必须返修的问题则列出 `R1, R2...` 并在末行输出 `[VERDICT: REVISE]`。\n\n"
    ),
    ("dsh", "s7_revise"): (
        "你担任【论文/基金主笔撰稿人（Lead Author）】。\n"
        + ACADEMIC_SHARED_RULES
        + "\n请严格对照总主编签发的《逐条返修指令单》，对首轮文稿逐项落实修改。注意：完整保留未被指出问题的高质量段落（严禁删减缩水），输出修订后的完整全文，并在文末附简短的逐条修改说明（Response Summary）。\n\n"
    ),
}

VERDICT_TAIL_GENERAL = (
    "\n【强制格式】在回复最末尾单独占一行输出精确结论标签："
    "若无实质性硬伤无需打回重做则输出 `[VERDICT: PASS]`；"
    "若存在必须修改的问题则列出 `R1, R2...` 并在末行输出 `[VERDICT: REVISE]`。\n\n"
)


def _decorate_prompt(target: str, stage: str | None, domain: str, prompt: str) -> str:
    if not stage:
        return prompt
    if domain == "academic":
        prefix = ROLE_PROMPTS_ACADEMIC.get((target, stage), "")
        return prefix + prompt if prefix else prompt
    # general domain fallback (only ensures verdict tags on s3/s6)
    if stage in ("s3_plan_eval", "s6_manuscript_review"):
        return VERDICT_TAIL_GENERAL + prompt
    return prompt


def _extract_verdict(text: str) -> str:
    matches = re.findall(r"\[VERDICT:\s*(PASS|REVISE)\]", text, flags=re.IGNORECASE)
    return matches[-1].upper() if matches else "REVISE"


def _ensure_codex_guard() -> None:
    """Ensure local claude-guard (127.0.0.1:8787) used by Codex OneModel is listening."""
    try:
        with socket.create_connection(("127.0.0.1", 8787), timeout=0.8):
            return
    except OSError:
        pass

    home = Path.home()
    guard_script = home / ".claude-mcp" / "guard" / "server.mjs"
    node_exe = Path(shutil.which("node") or "node")
    cmd_node = str(node_exe) if node_exe.exists() else "node"
    if not guard_script.exists():
        return

    env = os.environ.copy()
    env.setdefault("NODE_USE_ENV_PROXY", "1")
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(
        subprocess, "DETACHED_PROCESS", 0
    )
    subprocess.Popen(
        [cmd_node, str(guard_script)],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=env,
        creationflags=creationflags,
    )
    for _ in range(15):
        time.sleep(0.2)
        try:
            with socket.create_connection(("127.0.0.1", 8787), timeout=0.5):
                return
        except OSError:
            continue


def _base_env() -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env.setdefault("NODE_USE_ENV_PROXY", "1")
    return env


def run_claude(prompt: str, cwd: str | None, timeout: int) -> tuple[int, str]:
    claude_bin = Path.home() / ".local" / "bin" / "claude.exe"
    exe = str(claude_bin) if claude_bin.exists() else "claude.cmd"
    cmd = [
        exe,
        "--model",
        "claude-opus-5-5",
        "--effort",
        "medium",
        "-p",
    ]
    proc = subprocess.run(
        cmd,
        input=prompt,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        cwd=cwd,
        env=_base_env(),
        timeout=timeout,
    )
    out = (proc.stdout or "").strip()
    err = (proc.stderr or "").strip()
    if proc.returncode != 0 and not out:
        return proc.returncode, f"[claude error exit={proc.returncode}]\n{err}"
    return proc.returncode, out


def run_codex(
    prompt: str, cwd: str | None, sandbox: str, timeout: int
) -> tuple[int, str]:
    _ensure_codex_guard()
    codex_bin = (
        Path(os.environ.get("LOCALAPPDATA", ""))
        / "Programs"
        / "OpenAI"
        / "Codex"
        / "bin"
        / "codex.exe"
    )
    exe = str(codex_bin) if codex_bin.exists() else "codex"
    out_file = (
        Path(os.environ.get("TEMP", "."))
        / f"codex_last_{os.getpid()}_{int(time.time()*1000)}.txt"
    )
    cmd = [
        exe,
        "exec",
        "--skip-git-repo-check",
        "--sandbox",
        sandbox,
        "-m",
        "gpt-6.2-astra",
        "-c",
        'model_reasoning_effort="high"',
        "-o",
        str(out_file),
        "-",
    ]
    try:
        proc = subprocess.run(
            cmd,
            input=prompt,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            cwd=cwd,
            env=_base_env(),
            timeout=timeout,
        )
        if out_file.exists():
            msg = out_file.read_text(encoding="utf-8", errors="replace").strip()
            if msg:
                return proc.returncode, msg
        combined = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
        return proc.returncode, combined
    finally:
        try:
            out_file.unlink(missing_ok=True)
        except OSError:
            pass


def run_dsh(
    prompt: str, cwd: str | None, write_mode: bool, timeout: int
) -> tuple[int, str]:
    dsh_cmd = Path(os.environ.get("APPDATA", "")) / "npm" / "dsh.cmd"
    exe = str(dsh_cmd) if dsh_cmd.exists() else "dsh.cmd"
    cmd = [exe, "--profile", "headless", "--approval-policy", "never"]
    if write_mode:
        cmd.extend(["--permission-mode", "workspace-write"])
        if cwd:
            cmd.extend(["--add-dir", str(Path(cwd).resolve())])
    cmd.append("-")
    proc = subprocess.run(
        cmd,
        input=prompt,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        cwd=cwd,
        env=_base_env(),
        timeout=timeout,
    )
    out = (proc.stdout or "").strip()
    err = (proc.stderr or "").strip()
    if not out and err:
        return proc.returncode, f"[dsh exit={proc.returncode}]\n{err}"
    return proc.returncode, out


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Run Council Swarm external CLI models.")
    parser.add_argument(
        "--target",
        required=True,
        choices=["claude", "codex", "panel", "dsh"],
        help="Which CLI target to invoke (`panel` runs claude + codex in parallel).",
    )
    parser.add_argument(
        "--stage",
        default=None,
        choices=[
            "s1_review",
            "s3_plan_eval",
            "s5_draft",
            "s6_manuscript_review",
            "s7_revise",
        ],
        help="Pipeline stage ID used to inject the isolated role prompt.",
    )
    parser.add_argument(
        "--domain",
        default="academic",
        choices=["academic", "general"],
        help="Prompt domain (`academic` by default; `general` only when explicitly requested).",
    )
    parser.add_argument(
        "--prompt-file",
        required=True,
        help="UTF-8 file containing the task/stage input.",
    )
    parser.add_argument(
        "--out-file",
        help="Optional UTF-8 file path to write the output to.",
    )
    parser.add_argument(
        "--cwd",
        default=None,
        help="Working directory for the CLI invocation.",
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="Enable workspace-write mode (used when writing files into a repo).",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=480,
        help="Per-CLI timeout in seconds (default: 480).",
    )
    args = parser.parse_args()

    raw_prompt = Path(args.prompt_file).read_text(encoding="utf-8")

    if args.target == "claude":
        p = _decorate_prompt("claude", args.stage, args.domain, raw_prompt)
        code, text = run_claude(p, args.cwd, args.timeout)
    elif args.target == "codex":
        p = _decorate_prompt("codex", args.stage, args.domain, raw_prompt)
        sandbox = "workspace-write" if args.write else "read-only"
        code, text = run_codex(p, args.cwd, sandbox, args.timeout)
    elif args.target == "panel":
        p_claude = _decorate_prompt("claude", args.stage, args.domain, raw_prompt)
        p_codex = _decorate_prompt("codex", args.stage, args.domain, raw_prompt)
        with ThreadPoolExecutor(max_workers=2) as pool:
            f_claude = pool.submit(run_claude, p_claude, args.cwd, args.timeout)
            f_codex = pool.submit(
                run_codex, p_codex, args.cwd, "read-only", args.timeout
            )
            c_code, c_text = f_claude.result()
            x_code, x_text = f_codex.result()
        code = 0 if (c_code == 0 and x_code == 0) else 1
        verdict_line = ""
        if args.stage in ("s3_plan_eval", "s6_manuscript_review"):
            vc = _extract_verdict(c_text)
            vx = _extract_verdict(x_text)
            both_pass = vc == "PASS" and vx == "PASS"
            verdict_line = (
                f"\n\n---\n`[PANEL_VERDICTS: claude={vc}, codex={vx}, panel_all_pass={str(both_pass).lower()}]`"
            )
        text = (
            "### [Reviewer #1 · Claude CLI · claude-opus-5-5 (medium)]\n"
            f"{c_text}\n\n"
            "### [Reviewer #2 · Codex CLI · gpt-6.2-astra (high)]\n"
            f"{x_text}{verdict_line}"
        )
    else:
        p = _decorate_prompt("dsh", args.stage, args.domain, raw_prompt)
        code, text = run_dsh(p, args.cwd, args.write, args.timeout)

    if args.out_file:
        out_path = Path(args.out_file)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text, encoding="utf-8")

    print(text)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
