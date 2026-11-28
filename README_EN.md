# AgyCouncil

<p align="center"><img src="assets/banner.jpg" alt="AgyCouncil banner" width="100%"></p>

<p align="center">
  <a href="README.md">简体中文</a> &nbsp;·&nbsp; <b>English</b>
</p>

> **A multi-model statutory review council · Swarm workflow for academic writing and strict peer review**
> Antigravity-led Multi-Model Swarm Peer-Review, Dual-Stage Synthesis & Academic Drafting Pipeline

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-blue)]()
[![Antigravity](https://img.shields.io/badge/Google%20Antigravity-Swarm%20Skill-4285F4)]()

**AgyCouncil** (`Agy` = Antigravity, `Council` = the review board) is a **native Swarm multi-model collaboration skill (`review`)** built for **Google Antigravity**.

Through the built-in Swarm shared message board, it turns the three local CLI engines plus Antigravity's built-in models into an editorial office: **three independent blind reviews → associate-editor synthesis → panel re-review → editor-in-chief decision → lead-author drafting → peer verification → revision and final polish**, with **all-pass early exit** at the critical gates and a **zero-pollution prompt isolation** design.

---

## ✨ Highlights

1. **Genuinely heterogeneous review (no single-model blind spots)**
   - **Reviewer #1 — Claude Opus 5.5 (`medium`)**, invoked via the local `claude` CLI: argument-chain closure, research-gap validity, overclaiming control, academic prose quality.
   - **Reviewer #2 — Codex GPT-6.2-Astra (`high`)**, invoked via the local `codex` CLI: formal definitions, LaTeX symbol/subscript consistency, experiments/ablations/statistics, logic holes.
   - **Reviewer #3 — Gemini 4 Carbon (`medium`)**, a built-in Swarm member: macro structure, information density, reader cognitive load, hallucination audit.
2. **Two-tier editorial synthesis + a dedicated lead author**
   - **Associate Editor — Gemini 4 Hydrogen (`medium`)**: merges the three first-round reports, resolves conflicts, produces `plan_v1.md`.
   - **Editor-in-Chief — Gemini 4 Neon (`medium`)**: signs off `plan_final.md`, issues the de-duplicated fix list `fix_spec.md`, and **personally polishes the final manuscript**.
   - **Lead Author — DeepSeek V4.1 Flash (`high`)**: drafts the full text through the local `dsh` (DeepSeek Harness) CLI and applies every revision item.
3. **Two Chinese trigger phrases, zero everyday interference**
   - **`评审：…`** → full **8-step standard review**.
   - **`轻量评审：…`** → fast **5-step review** (skips the associate-editor synthesis and the plan re-review).
   - **Strict prompt isolation**: all academic rules and role prompts live inside the skill folder and are injected per call only — global `AGENTS.md` / `CLAUDE.md` / Codex / DSH configs are **never** touched, and merely saying the word "review" in daily work triggers nothing.
4. **All-pass early exit**
   - At stage 3 (plan re-review) and stage 6 (manuscript verification) every reviewer must end with `[VERDICT: PASS]` or `[VERDICT: REVISE]`. Three passes short-circuit the revision loop and save both time and quota.
5. **Hard academic guardrails (no hallucination, no AI tone)**
   - Fabricating references, DOIs, author-years or experimental values is forbidden; missing inputs must be left as `[待补文献: ...]` / `[待填实测数据: ...]`.
   - Empty grandstanding and high-frequency AI filler are banned — precise, restrained, falsifiable academic prose only.
   - For pure software-engineering tasks, say "general mode" to switch to `--domain general`.
6. **Guided setup after install**
   - The first activation runs **stage 0**: it self-checks `claude` / `codex` / `dsh` and hands you a checklist to confirm each engine one by one.
   - Engines that are not ready get a **Base URL + API Key + model name** written into your local `config/engines.local.json` — or kept in environment variables if you prefer not to store keys on disk.
   - The pipeline only starts once all three pass; downgrades are allowed solely with your explicit consent and are always disclosed in the final report.

---

## 🔄 Full review flow (stage 0 → stage 8)

> This is not an overview diagram: stage-0 configuration and re-test, all ten stage nodes, both early-exit branches, the revision loop, and the member responsible for each stage are drawn in one chart.

```mermaid
flowchart TD
    T["User trigger<br/>评审：… / 轻量评审：…"] --> S0["Stage 0 · Engine setup check<br/>run_cli_agent.py --doctor"]
    S0 --> Q0{"All three engines ready?"}
    Q0 -->|"No"| C0["Show the checklist, ask per engine<br/>has it been configured?"]
    C0 --> C1["Collect Base URL / API Key / model name<br/>write to config/engines.local.json"]
    C1 --> C2["--doctor --probe re-test"]
    C2 --> Q0
    Q0 -->|"Yes"| S1["Stage 1 · Three independent first-round reviews<br/>rev-carbon (Gemini Carbon) + cli-panel (Claude + Codex)"]
    S1 --> MODE{"Trigger mode"}
    MODE -->|"轻量评审 · 5 steps"| S4
    MODE -->|"评审 · 8 steps"| S2["Stage 2 · Associate editor synthesis<br/>syn-hydrogen → plan_v1.md"]
    S2 --> S3["Stage 3 · Panel re-reviews the plan<br/>rev-carbon + cli-panel, VERDICT on last line"]
    S3 --> V3{"Unanimous PASS?"}
    V3 -->|"Yes · short-circuit"| S4
    V3 -->|"No · absorb REVISE items"| S4
    S4["Stage 4 · Editor-in-chief finalizes the plan<br/>lead-neon → plan_final.md"]
    S4 --> S5["Stage 5 · Lead author writes the full draft<br/>dsh-exec (DeepSeek V4.1 Flash) → draft_v1.md"]
    S5 --> S6["Stage 6 · Panel verifies the manuscript<br/>rev-carbon + cli-panel, VERDICT on last line"]
    S6 --> V6{"Unanimous PASS?"}
    V6 -->|"Yes · short-circuit, skip revision"| S8
    V6 -->|"No · REVISE present"| S7["Stage 7 · Fix list issued, second revision<br/>lead-neon → fix_spec.md → dsh-exec → draft_v2.md"]
    S7 --> S8["Stage 8 · Editor-in-chief final polish<br/>lead-neon → final_deliverable.md"]
    S8 --> D["Delivery: final text + 3–5 line process note + open_board"]
```

### Members per stage

| Stage | Member(s) | Bound model / invocation | Output |
|---|---|---|---|
| 0 · Engine check | current session | `run_cli_agent.py --doctor` | engine table + `ENGINE_STATUS` |
| 1 · First-round review | `rev-carbon` + `cli-panel` | Gemini Carbon / Claude Opus 5.5 / Codex GPT-6.2-Astra | `s1_panel.md` |
| 2 · Synthesis (standard) | `syn-hydrogen` | Gemini 4 Hydrogen | `plan_v1.md` |
| 3 · Plan re-review (standard) | `rev-carbon` + `cli-panel` | as above | `VERDICT` each |
| 4 · Final plan | `lead-neon` | Gemini 4 Neon | `plan_final.md` |
| 5 · Full draft | `dsh-exec` | DeepSeek V4.1 Flash (`dsh`) | `draft_v1.md` |
| 6 · Manuscript review | `rev-carbon` + `cli-panel` | as above | `VERDICT` each |
| 7 · Revision (when not unanimous) | `lead-neon` → `dsh-exec` | Gemini Neon → DeepSeek | `fix_spec.md`, `draft_v2.md` |
| 8 · Final polish | `lead-neon` | Gemini 4 Neon | `final_deliverable.md` |

---

## 🛠️ Requirements

| Dependency | Version / requirement | Role |
|---|---|---|
| Google Antigravity | built-in `swarm` enabled | the editorial office itself |
| Python | >= 3.10 | runs the CLI bridge |
| `claude` (Claude Code CLI) | `claude-opus-5-5` available | Reviewer #1 |
| `codex` (OpenAI Codex CLI) | `gpt-6.2-astra` available | Reviewer #2 |
| `dsh` (DeepSeek Harness CLI) | `DEEPSEEK_API_KEY` in effect | Lead author |

---

## 🚀 Install

```powershell
# Windows
git clone https://github.com/jiusimao/AgyCouncil.git
cd AgyCouncil
.\install.ps1
```

```bash
# macOS / Linux
git clone https://github.com/jiusimao/AgyCouncil.git
cd AgyCouncil
./install.sh
```

Manual install: copy `skills/review` to `~/.gemini/config/skills/review` and `rules/review-shortcut.md` to `~/.gemini/config/rules/review-shortcut.md`.

The installer also creates `~/.gemini/config/skills/review/config/engines.local.json` (an existing file is **never** overwritten, so your keys survive upgrades) and then asks you to run the self-check once.

---

## ✅ First run: finish the three-engine setup (required)

Installing only places the files. **Which model, which account, and which endpoint to use is your decision** — so the skill starts with **stage 0** and asks you to confirm this checklist:

| # | Engine | Role | What you confirm |
|---|---|---|---|
| 1 | `claude` (Claude Code CLI) | Reviewer #1: argument chain / novelty boundary / prose | Installed and signed in? |
| 2 | `codex` (OpenAI Codex CLI) | Reviewer #2: methodology / symbols / evidence chain | Installed and signed in? |
| 3 | `dsh` (DeepSeek Harness CLI) | Lead author: drafting and revision | `DEEPSEEK_API_KEY` configured? |

You can also run the check yourself:

```bash
python3 ~/.gemini/config/skills/review/scripts/run_cli_agent.py --doctor
# Windows: python "$env:USERPROFILE\.gemini\config\skills\review\scripts\run_cli_agent.py" --doctor
```

Sample output:

```text
| # | Engine | Role | Executable | Model | Endpoint / key | Status |
| 1 | Claude CLI | Reviewer #1 ... | C:\Users\me\.local\bin\claude.exe | claude-opus-5-5 (medium) | official default / no key | ✅ ready |
| 2 | Codex CLI  | Reviewer #2 ... | C:\Users\me\...\codex.exe        | gpt-6.2-astra (high)    | official default / no key | ✅ ready |
| 3 | DSH        | Lead author ... | C:\Users\me\AppData\Roaming\npm\dsh.cmd | deepseek-flash (high) | official default / no key | ✅ ready |

ENGINE_STATUS claude=ok codex=ok dsh=ok
```

### Three ways to finish it

- **A. Already installed and signed in** → just confirm "done"; no URL or key needed.
- **B. Provide your own Base URL + API Key** (relay, proxy, self-hosted gateway) → run `--init-config`, then edit `config/engines.local.json`:

  ```json
  {
    "engines": {
      "claude": { "base_url": "https://your-proxy.example.com",    "api_key": "sk-xxxx", "model": "claude-opus-5-5" },
      "codex":  { "base_url": "https://your-proxy.example.com/v1", "api_key": "sk-xxxx", "model": "gpt-6.2-astra" },
      "dsh":    { "base_url": "https://api.deepseek.com",          "api_key": "sk-xxxx" }
    }
  }
  ```

  Keys stay on your machine; `engines.local.json` is git-ignored and always reported masked (`sk-t…cdef`).

- **C. Environment variables** → `ANTHROPIC_BASE_URL` / `ANTHROPIC_AUTH_TOKEN`, `OPENAI_BASE_URL` / `OPENAI_API_KEY`, `DEEPSEEK_BASE_URL` / `DEEPSEEK_API_KEY`; leave `api_key` empty in the config file.

Then re-test with `--doctor --probe` (it sends one tiny "reply OK" request per engine, consuming negligible quota). The pipeline starts only when all three are green.
Field-by-field instructions and troubleshooting: [`skills/review/references/engine-setup.md`](skills/review/references/engine-setup.md).

---

## 🎯 Usage examples

- **Full 8-step review**:
  > `评审：write the Method section of a paper on multimodal remote-sensing image fusion; the core idea is …`
- **Fast 5-step review**:
  > `轻量评审：polish and restructure the English abstract below …`
- **Non-academic engineering task**:
  > `评审（通用模式）：design and refactor the auth module of the current project`
- **Reconfigure engines**:
  > `重新配置引擎` — reruns stage 0 and touches only the engine you name

---

## 📁 Repository layout

```text
AgyCouncil/
├── README.md                            # Simplified Chinese README
├── README_EN.md                         # This English README
├── LICENSE
├── .gitignore
├── install.ps1                          # Windows installer (also seeds the config template)
├── install.sh                           # macOS / Linux installer
├── rules/
│   └── review-shortcut.md               # Chinese keyword routing for 评审 / 轻量评审
└── skills/
    └── review/
        ├── SKILL.md                     # Swarm orchestration (stage 0 setup + 8/5 steps + early exit)
        ├── config/
        │   └── engines.example.json     # Engine config template (copy to engines.local.json)
        ├── references/
        │   ├── prompts.md               # Isolated academic role prompts and guardrails
        │   └── engine-setup.md          # Stage-0 companion: engine setup and troubleshooting
        └── scripts/
            └── run_cli_agent.py         # UTF-8 parallel bridge + --doctor / --init-config
```

---

## 📄 License

[MIT](LICENSE)
