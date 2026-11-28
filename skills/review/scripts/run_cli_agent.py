#!/usr/bin/env python3
"""UTF-8 safe CLI runner, engine config checker & role-prompt injector.

Two responsibilities:

1. ``--doctor`` / ``--init-config``: onboarding self-check for the three local
   engines (``claude`` / ``codex`` / ``dsh``). AgyCouncil ships only skill files;
   installing cannot know which models the user pays for, so this step exists to
   let the user confirm each engine and, when an engine is not set up yet, fill
   in a Base URL + API Key into ``config/engines.local.json``.
2. Pipeline runs: inject the isolated role prompt into a single subprocess stdin
   payload. No global config file is ever modified, so daily use of Claude,
   Codex, or DSH stays completely unaffected.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time

SKILL_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = SKILL_ROOT / "config"
LOCAL_CONFIG = CONFIG_DIR / "engines.local.json"
EXAMPLE_CONFIG = CONFIG_DIR / "engines.example.json"

IS_WINDOWS = os.name == "nt"

# ---------------------------------------------------------------------------
# Engine defaults (overridden by config/engines.local.json)
# ---------------------------------------------------------------------------

DEFAULT_ENGINES: dict[str, dict] = {
    "claude": {
        "label": "Claude CLI",
        "role": "Reviewer #1 · 论证链 / 创新边界 / 学术文风",
        "enabled": True,
        "bin": "",
        "model": "claude-opus-5-5",
        "effort": "medium",
        "base_url": "",
        "api_key": "",
        "api_key_env": "ANTHROPIC_API_KEY",
        "extra_args": [],
    },
    "codex": {
        "label": "Codex CLI",
        "role": "Reviewer #2 · 方法学 / 形式化符号 / 实验证据链",
        "enabled": True,
        "bin": "",
        "model": "gpt-6.2-astra",
        "effort": "high",
        "base_url": "",
        "api_key": "",
        "api_key_env": "OPENAI_API_KEY",
        "extra_args": [],
    },
    "dsh": {
        "label": "DeepSeek Harness (DSH)",
        "role": "主笔撰稿人 · 阶段 5 撰稿 / 阶段 7 返修",
        "enabled": True,
        "bin": "",
        "model": "deepseek-flash",
        "effort": "high",
        "base_url": "",
        "api_key": "",
        "api_key_env": "DEEPSEEK_API_KEY",
        "extra_args": [],
    },
}

ENGINE_ENV = {
    "claude": {"base": "ANTHROPIC_BASE_URL", "key": ["ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_API_KEY"]},
    "codex": {"base": "OPENAI_BASE_URL", "key": ["OPENAI_API_KEY"]},
    "dsh": {"base": "DEEPSEEK_BASE_URL", "key": ["DEEPSEEK_API_KEY"]},
}


def _env_path(var: str, *parts: str) -> Path | None:
    root = os.environ.get(var, "")
    return Path(root).joinpath(*parts) if root else None


def _platform_defaults(name: str) -> list[str]:
    """Well-known install locations, tried before falling back to PATH."""
    home = Path.home()
    candidates: list[Path | None] = []
    if name == "claude":
        candidates = [home / ".local" / "bin" / "claude.exe", home / ".local" / "bin" / "claude"]
    elif name == "codex":
        candidates = [
            _env_path("LOCALAPPDATA", "Programs", "OpenAI", "Codex", "bin", "codex.exe"),
            home / ".codex" / "bin" / "codex",
        ]
    elif name == "dsh":
        candidates = [_env_path("APPDATA", "npm", "dsh.cmd"), home / ".local" / "bin" / "dsh"]
    return [str(p) for p in candidates if p and p.exists()]


def _fallback_bin(name: str) -> str:
    if IS_WINDOWS and name in ("claude", "dsh"):
        return f"{name}.cmd"
    return name


def resolve_bin(name: str, cfg: dict) -> str | None:
    """Resolve the executable for an engine: explicit config → known paths → PATH."""
    configured = str(cfg.get("bin") or "").strip()
    if configured:
        p = Path(configured).expanduser()
        if p.exists():
            return str(p)
        found = shutil.which(configured)
        return found or None
    for candidate in _platform_defaults(name):
        return candidate
    return shutil.which(_fallback_bin(name))


def resolve_secret(cfg: dict) -> tuple[str, str]:
    """Return (secret, source) where source is 'config' | 'env:NAME' | ''."""
    inline = str(cfg.get("api_key") or "").strip()
    if inline:
        return inline, "config"
    env_name = str(cfg.get("api_key_env") or "").strip()
    if env_name and os.environ.get(env_name):
        return os.environ[env_name].strip(), f"env:{env_name}"
    for alt in ENGINE_ENV.get(str(cfg.get("_name")), {}).get("key", []):
        if os.environ.get(alt):
            return os.environ[alt].strip(), f"env:{alt}"
    return "", ""


def load_config(path: str | None = None) -> dict:
    """Load engines.local.json (falls back to the example file, then defaults)."""
    candidates: list[Path] = []
    if path:
        candidates.append(Path(path).expanduser())
    candidates.extend([LOCAL_CONFIG, EXAMPLE_CONFIG])
    raw: dict = {}
    used: Path | None = None
    for candidate in candidates:
        if candidate.exists():
            try:
                raw = json.loads(candidate.read_text(encoding="utf-8"))
                used = candidate
                break
            except (OSError, json.JSONDecodeError) as exc:
                print(f"[config] 读取 {candidate} 失败：{exc}", file=sys.stderr)
                continue

    engines: dict[str, dict] = {}
    user_engines = (raw.get("engines") or {}) if isinstance(raw, dict) else {}
    for name, defaults in DEFAULT_ENGINES.items():
        merged = dict(defaults)
        merged.update({k: v for k, v in (user_engines.get(name) or {}).items() if v is not None})
        merged["_name"] = name
        engines[name] = merged
    return {"engines": engines, "source": str(used) if used else "<built-in defaults>"}


def _inject_credentials(name: str, cfg: dict, env: dict[str, str]) -> dict[str, str]:
    """Export Base URL / API Key for engines that are configured by hand."""
    mapping = ENGINE_ENV.get(name, {})
    base_url = str(cfg.get("base_url") or "").strip()
    if base_url and mapping.get("base"):
        env[mapping["base"]] = base_url
    secret, _ = resolve_secret(cfg)
    if secret:
        for key_var in mapping.get("key", []):
            env.setdefault(key_var, secret)
    return env


# ---------------------------------------------------------------------------
# Role prompts (injected per subprocess only, never written to disk)
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Engine runners
# ---------------------------------------------------------------------------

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


def _base_env(name: str, cfg: dict) -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env.setdefault("NODE_USE_ENV_PROXY", "1")
    return _inject_credentials(name, cfg, env)


def run_claude(prompt: str, cwd: str | None, timeout: int, cfg: dict) -> tuple[int, str]:
    exe = resolve_bin("claude", cfg) or _fallback_bin("claude")
    cmd = [exe, "--model", str(cfg.get("model") or "claude-opus-5-5")]
    effort = str(cfg.get("effort") or "").strip()
    if effort:
        cmd.extend(["--effort", effort])
    cmd.append("-p")
    cmd.extend(str(a) for a in (cfg.get("extra_args") or []))
    proc = subprocess.run(
        cmd,
        input=prompt,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        cwd=cwd,
        env=_base_env("claude", cfg),
        timeout=timeout,
    )
    out = (proc.stdout or "").strip()
    err = (proc.stderr or "").strip()
    if proc.returncode != 0 and not out:
        return proc.returncode, f"[claude error exit={proc.returncode}]\n{err}"
    return proc.returncode, out


def run_codex(
    prompt: str, cwd: str | None, sandbox: str, timeout: int, cfg: dict
) -> tuple[int, str]:
    _ensure_codex_guard()
    exe = resolve_bin("codex", cfg) or _fallback_bin("codex")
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
        str(cfg.get("model") or "gpt-6.2-astra"),
        "-c",
        f'model_reasoning_effort="{cfg.get("effort") or "high"}"',
        "-o",
        str(out_file),
    ]
    cmd.extend(str(a) for a in (cfg.get("extra_args") or []))
    cmd.append("-")
    try:
        proc = subprocess.run(
            cmd,
            input=prompt,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            cwd=cwd,
            env=_base_env("codex", cfg),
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
    prompt: str, cwd: str | None, write_mode: bool, timeout: int, cfg: dict
) -> tuple[int, str]:
    exe = resolve_bin("dsh", cfg) or _fallback_bin("dsh")
    cmd = [exe, "--profile", "headless", "--approval-policy", "never"]
    if write_mode:
        cmd.extend(["--permission-mode", "workspace-write"])
        if cwd:
            cmd.extend(["--add-dir", str(Path(cwd).resolve())])
    cmd.extend(str(a) for a in (cfg.get("extra_args") or []))
    cmd.append("-")
    proc = subprocess.run(
        cmd,
        input=prompt,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        cwd=cwd,
        env=_base_env("dsh", cfg),
        timeout=timeout,
    )
    out = (proc.stdout or "").strip()
    err = (proc.stderr or "").strip()
    if not out and err:
        return proc.returncode, f"[dsh exit={proc.returncode}]\n{err}"
    return proc.returncode, out


# ---------------------------------------------------------------------------
# Onboarding: config init & doctor
# ---------------------------------------------------------------------------

def mask(secret: str) -> str:
    if not secret:
        return "—"
    if len(secret) <= 8:
        return "*" * len(secret)
    return f"{secret[:4]}…{secret[-4:]}"


def init_config() -> int:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if LOCAL_CONFIG.exists():
        print(f"[init-config] 已存在，不覆盖：{LOCAL_CONFIG}")
        return 0
    if not EXAMPLE_CONFIG.exists():
        print(f"[init-config] 缺少模板文件：{EXAMPLE_CONFIG}", file=sys.stderr)
        return 1
    LOCAL_CONFIG.write_text(EXAMPLE_CONFIG.read_text(encoding="utf-8"), encoding="utf-8")
    if not IS_WINDOWS:
        try:
            LOCAL_CONFIG.chmod(0o600)
        except OSError:
            pass
    print(f"[init-config] 已生成配置文件：{LOCAL_CONFIG}")
    print("请逐项填写 base_url / api_key（或改用环境变量），完成后运行 --doctor 复检。")
    return 0


def doctor(cfg: dict, probe: bool, timeout: int) -> int:
    engines = cfg["engines"]
    rows: list[list[str]] = []
    summary: list[str] = []
    all_ok = True

    print("### AgyCouncil 引擎配置自检（阶段 0）")
    print()
    print(f"配置文件：`{cfg['source']}`")
    print()
    print("| # | 引擎 | 承担角色 | 可执行文件 | 模型 | 接口 / 密钥 | 状态 |")
    print("|---|---|---|---|---|---|---|")
    for idx, (name, c) in enumerate(engines.items(), start=1):
        exe = resolve_bin(name, c)
        secret, source = resolve_secret(c)
        base_url = str(c.get("base_url") or "").strip()
        if not c.get("enabled", True):
            status = "⏸ 已停用"
            all_ok = False
        elif not exe:
            status = "❌ 未安装 / 路径未找到"
            all_ok = False
        elif probe:
            status = _probe_engine(name, c, timeout)
            if not status.startswith("✅"):
                all_ok = False
        else:
            status = "✅ 已就绪（未做联通性探测）"
        iface = base_url or ("官方默认" if not base_url else "")
        if secret:
            iface = f"{iface} / key {mask(secret)}（{source}）"
        else:
            iface = f"{iface} / 未填 key"
        rows.append(
            [
                str(idx),
                c.get("label", name),
                c.get("role", ""),
                exe or "—",
                f"{c.get('model', '—')} ({c.get('effort', '—')})",
                iface,
                status,
            ]
        )
        summary.append(f"{name}={'ok' if status.startswith('✅') else 'needs_attention'}")

    for row in rows:
        print("| " + " | ".join(row) + " |")

    print()
    print("```text")
    print("ENGINE_STATUS " + " ".join(summary))
    print("```")
    print()
    if all_ok:
        print("结论：三个引擎均已就绪，可以直接进入阶段 1。")
        return 0
    print("结论：存在未就绪引擎。请按 `references/engine-setup.md` 补齐：")
    print("  1) 已完成安装并登录的用户 → 直接确认“已完成”，无需填写 URL/KEY；")
    print("  2) 需要自填接口的用户 → 编辑 config/engines.local.json 的 base_url / api_key，或设置对应环境变量；")
    print("  3) 补齐后重新运行本命令（加 --probe 可做真实连通性验证）。")
    return 1


def _probe_engine(name: str, cfg: dict, timeout: int) -> str:
    probe_cfg = dict(cfg)
    prompt = "只回复两个字符：OK"
    try:
        if name == "claude":
            code, text = run_claude(prompt, None, timeout, probe_cfg)
        elif name == "codex":
            code, text = run_codex(prompt, None, "read-only", timeout, probe_cfg)
        else:
            code, text = run_dsh(prompt, None, False, timeout, probe_cfg)
    except FileNotFoundError:
        return "❌ 可执行文件不存在"
    except subprocess.TimeoutExpired:
        return f"❌ 探测超时（>{timeout}s）"
    except OSError as exc:
        return f"❌ 无法启动：{exc}"
    if code == 0 and text.strip():
        head = text.strip().splitlines()[0][:40]
        return f"✅ 联通正常（返回：{head}）"
    snippet = (text or "").strip().splitlines()
    detail = snippet[0][:80] if snippet else "无输出"
    return f"❌ 调用失败 exit={code}：{detail}"


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="AgyCouncil engine self-check & external CLI model runner."
    )
    parser.add_argument(
        "--target",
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
    parser.add_argument("--prompt-file", help="UTF-8 file containing the task/stage input.")
    parser.add_argument("--out-file", help="Optional UTF-8 file path to write the output to.")
    parser.add_argument("--cwd", default=None, help="Working directory for the CLI invocation.")
    parser.add_argument(
        "--write",
        action="store_true",
        help="Enable workspace-write mode (used when writing files into a repo).",
    )
    parser.add_argument(
        "--timeout", type=int, default=480, help="Per-CLI timeout in seconds (default: 480)."
    )
    parser.add_argument(
        "--config",
        default=None,
        help="Path to engines.local.json (default: <skill>/config/engines.local.json).",
    )
    parser.add_argument(
        "--init-config",
        action="store_true",
        help="Create config/engines.local.json from the bundled example (never overwrites).",
    )
    parser.add_argument(
        "--doctor",
        action="store_true",
        help="Print the engine configuration table required by stage 0 onboarding.",
    )
    parser.add_argument(
        "--probe",
        action="store_true",
        help="With --doctor: send one tiny request per engine to verify connectivity.",
    )
    args = parser.parse_args()

    if args.init_config:
        return init_config()

    cfg = load_config(args.config)

    if args.doctor:
        return doctor(cfg, args.probe, min(args.timeout, 120))

    if not args.target or not args.prompt_file:
        parser.error("--target 与 --prompt-file 为流水线执行的必填参数")

    engines = cfg["engines"]
    raw_prompt = Path(args.prompt_file).read_text(encoding="utf-8")

    if args.target == "claude":
        p = _decorate_prompt("claude", args.stage, args.domain, raw_prompt)
        code, text = run_claude(p, args.cwd, args.timeout, engines["claude"])
    elif args.target == "codex":
        p = _decorate_prompt("codex", args.stage, args.domain, raw_prompt)
        sandbox = "workspace-write" if args.write else "read-only"
        code, text = run_codex(p, args.cwd, sandbox, args.timeout, engines["codex"])
    elif args.target == "panel":
        p_claude = _decorate_prompt("claude", args.stage, args.domain, raw_prompt)
        p_codex = _decorate_prompt("codex", args.stage, args.domain, raw_prompt)
        with ThreadPoolExecutor(max_workers=2) as pool:
            f_claude = pool.submit(run_claude, p_claude, args.cwd, args.timeout, engines["claude"])
            f_codex = pool.submit(
                run_codex, p_codex, args.cwd, "read-only", args.timeout, engines["codex"]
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
            "### [Reviewer #1 · Claude CLI · "
            f"{engines['claude'].get('model')} ({engines['claude'].get('effort')})]\n"
            f"{c_text}\n\n"
            "### [Reviewer #2 · Codex CLI · "
            f"{engines['codex'].get('model')} ({engines['codex'].get('effort')})]\n"
            f"{x_text}{verdict_line}"
        )
    else:
        p = _decorate_prompt("dsh", args.stage, args.domain, raw_prompt)
        code, text = run_dsh(p, args.cwd, args.write, args.timeout, engines["dsh"])

    if args.out_file:
        out_path = Path(args.out_file)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text, encoding="utf-8")

    print(text)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
