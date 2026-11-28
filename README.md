# AgyCouncil

<p align="center"><img src="assets/banner.jpg" alt="AgyCouncil banner" width="100%"></p>

<p align="center">
  <b>简体中文</b> &nbsp;·&nbsp; <a href="README_EN.md">English</a>
</p>

> **多模型法定会审团 · 科研写作与严格评审 Swarm 工作流**
> Antigravity-led Multi-Model Swarm Peer-Review, Dual-Stage Synthesis & Academic Drafting Pipeline

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-blue)]()
[![Antigravity](https://img.shields.io/badge/Google%20Antigravity-Swarm%20Skill-4285F4)]()

**AgyCouncil**（`Agy` 即 Antigravity 反重力 + `Council` 多模型合议会审团）是一个专为 **Google Antigravity** 打造的 **原生 Swarm 多模型协作技能（`review`）**。

它通过内置 Swarm 共享留言板，将本机三大 CLI 引擎与 Antigravity 内置多模型编排成一座**“编辑部”**——**三方独立盲审 → 副主编初汇 → 三方复评 → 总主编定案 → 主笔撰稿 → 三方同行验审 → 返修与主编终审精修**，并在关键节点引入**全票通过提前短路（Early-Exit）**与**平时零污染的隔离提示词机制**。

---

## ✨ 核心亮点

1. **真·多模型异构会审（避免单一模型盲点）**
   - **Reviewer #1 — Claude Opus 5.5 (`medium`)**：通过本机 `claude` CLI 调用，专注论证链闭环、Research Gap 真实性、防过度声称（Overclaiming）与学术文风地道度。
   - **Reviewer #2 — Codex GPT-6.2-Astra (`high`)**：通过本机 `codex` CLI 调用，专注形式化定义、LaTeX 公式/上下标一致性、实验/消融/统计严谨度与逻辑漏洞。
   - **Reviewer #3 — Gemini 4 Carbon (`medium`)**：Antigravity 内置 Swarm 成员，专注篇章宏观架构、信息密度、读者认知负荷与防幻觉稽核。
2. **双级主编汇总 + 专业主笔执行**
   - **副主编（Associate Editor）— Gemini 4 Hydrogen (`medium`)**：整合三方初审意见、消解分歧，产出结构化初版写作方案 `plan_v1.md`。
   - **总主编（Editor-in-Chief）— Gemini 4 Neon (`medium`)**：拍板终版方案 `plan_final.md`、签发去重后的逐条返修单 `fix_spec.md`，并在终审阶段**亲自精修微调定稿**。
   - **主笔撰稿人（Lead Author）— DeepSeek V4.1 Flash (`high`)**：通过本机 `dsh`（DeepSeek Harness）CLI 高速产出完整正文并逐条落实返修。
3. **双档位中文极简触发 + 平时零干扰**
   - **`评审：……`** → 启动 **完整 8 步标准会审**。
   - **`轻量评审：……`** → 启动 **快速 5 步会审**（跳过副主编初汇与二次方案复评，由 Neon 直接定案进撰稿）。
   - **严格提示词隔离**：所有科研写作规则与角色提示词仅存放在技能目录内部，**不污染全局 `AGENTS.md` / `CLAUDE.md` / Codex / DSH 配置**；日常写代码、聊天或随口提到“评审”二字均不会误触发。
4. **全票 PASS 提前短路（Early-Exit）**
   - 阶段 3（方案复评）与阶段 6（文稿验审）强制三位审稿人末行输出 `[VERDICT: PASS]` / `[VERDICT: REVISE]`；一旦三方全票 `PASS`，自动跳过冗长返修直接收口，省时省额度。
5. **科研硬红线（零幻觉 · 去 AI 腔）**
   - 严禁捏造参考文献、DOI、作者年份或实验数据，缺处强制显式标注 `[待补文献: ...]` / `[待填实测数据: ...]`；
   - 禁用空洞拔高与高频 AI 连接套话，保持克制、精准、可证伪的学术表达。
   - 若某次需要处理纯软件工程/非科研任务，只需说明「通用模式」即可自动切换 `--domain general`。
6. **安装后引导式配置（不为难用户）**
   - 首次激活先走**阶段 0**：自动自检 `claude` / `codex` / `dsh` 三个引擎，把结果做成确认表请用户逐项勾选「是否已配置」；
   - 没配好的引擎，按用户的口述把 **Base URL + API Key + 模型名** 写进本机 `config/engines.local.json`；不想落盘可改用环境变量；
   - 全部打通才进入阶段 1，缺项只能在用户明确同意后降级，且必须在汇报里注明。

---

## 🔄 完整评审流程图（阶段 0 → 阶段 8）

> 这不是概览图：阶段 0 的配置确认与复测、10 个阶段节点、两处 Early-Exit 短路、一次返修回环、以及每个阶段由谁执行，全部画在同一张图里。

```mermaid
flowchart TD
    T["用户触发<br/>评审：… / 轻量评审：…"] --> S0["阶段 0 · 引擎配置确认<br/>run_cli_agent.py --doctor"]
    S0 --> Q0{"三引擎全部可用？"}
    Q0 -->|"否"| C0["向用户出示确认表，逐引擎询问<br/>是否已完成配置"]
    C0 --> C1["未完成的收集 Base URL / API Key / 模型名<br/>写入 config/engines.local.json"]
    C1 --> C2["--doctor --probe 复测"]
    C2 --> Q0
    Q0 -->|"是"| S1["阶段 1 · 三方并行独立初审<br/>rev-carbon（Gemini Carbon）+ cli-panel（Claude + Codex）"]
    S1 --> MODE{"触发档位"}
    MODE -->|"轻量评审 · 5 步"| S4
    MODE -->|"评审 · 标准 8 步"| S2["阶段 2 · 副主编初汇三方意见<br/>syn-hydrogen → plan_v1.md"]
    S2 --> S3["阶段 3 · 三方并行复评初版方案<br/>rev-carbon + cli-panel，末行输出 VERDICT"]
    S3 --> V3{"三方全票 PASS？"}
    V3 -->|"是 · 短路"| S4
    V3 -->|"否 · 吸收 REVISE 条目"| S4
    S4["阶段 4 · 总主编拍板终版方案<br/>lead-neon → plan_final.md"]
    S4 --> S5["阶段 5 · 主笔撰写完整正文<br/>dsh-exec（DeepSeek V4.1 Flash）→ draft_v1.md"]
    S5 --> S6["阶段 6 · 三方并行同行验审<br/>rev-carbon + cli-panel，末行输出 VERDICT"]
    S6 --> V6{"三方全票 PASS？"}
    V6 -->|"是 · 短路，跳过返修"| S8
    V6 -->|"否 · 存在 REVISE"| S7["阶段 7 · 签发返修单并二次修订<br/>lead-neon → fix_spec.md → dsh-exec → draft_v2.md"]
    S7 --> S8["阶段 8 · 主编终审并亲自精修定稿<br/>lead-neon → final_deliverable.md"]
    S8 --> D["交付：定稿内容 + 3~5 行流程说明 + open_board"]
```

### 成员与阶段对照

| 阶段 | 执行成员 | 绑定模型 / 调用方式 | 产出 |
|---|---|---|---|
| 0 · 引擎配置确认 | 当前会话 | `run_cli_agent.py --doctor` | 引擎状态表 + `ENGINE_STATUS` |
| 1 · 三方独立初审 | `rev-carbon` + `cli-panel` | Gemini Carbon / Claude Opus 5.5 / Codex GPT-6.2-Astra | `s1_panel.md` |
| 2 · 副主编初汇（标准模式） | `syn-hydrogen` | Gemini 4 Hydrogen | `plan_v1.md` |
| 3 · 方案复评（标准模式） | `rev-carbon` + `cli-panel` | 同上 | 各自 `VERDICT` |
| 4 · 终版方案定案 | `lead-neon` | Gemini 4 Neon | `plan_final.md` |
| 5 · 完整正文撰稿 | `dsh-exec` | DeepSeek V4.1 Flash（`dsh`） | `draft_v1.md` |
| 6 · 同行验审 | `rev-carbon` + `cli-panel` | 同上 | 各自 `VERDICT` |
| 7 · 返修（未全票时） | `lead-neon` → `dsh-exec` | Gemini Neon → DeepSeek | `fix_spec.md`、`draft_v2.md` |
| 8 · 终审精修 | `lead-neon` | Gemini 4 Neon | `final_deliverable.md` |

---

## 🛠️ 前置依赖

| 依赖 | 版本 / 要求 | 说明 |
|---|---|---|
| Google Antigravity | 已启用内置 `swarm` | 会审团的“编辑部”本体 |
| Python | >= 3.10 | 运行 CLI 桥接脚本 |
| `claude`（Claude Code CLI） | 可用 `claude-opus-5-5` | Reviewer #1 |
| `codex`（OpenAI Codex CLI） | 可用 `gpt-6.2-astra` | Reviewer #2 |
| `dsh`（DeepSeek Harness CLI） | 已生效 `DEEPSEEK_API_KEY` | 主笔撰稿 |

---

## 🚀 安装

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

手动安装（跨平台通用）：把 `skills/review` 复制到 `~/.gemini/config/skills/review`，把 `rules/review-shortcut.md` 复制到 `~/.gemini/config/rules/review-shortcut.md`。

安装脚本会额外生成 `~/.gemini/config/skills/review/config/engines.local.json`（若已存在则**不覆盖**，保护你填过的 Key），然后提示你运行一次自检。

---

## ✅ 首次使用：先配合完成 3 个引擎的配置（必读）

安装只是把文件放到位，**用哪个模型、哪个账号、走哪个接口，只能由你本人确认**。所以技能在第一次被触发时会先做**阶段 0**，请你逐项确认下表：

| # | 引擎 | 承担角色 | 需要你确认 |
|---|---|---|---|
| 1 | `claude`（Claude Code CLI） | Reviewer #1：论证链 / 创新边界 / 学术文风 | 是否已安装并登录？ |
| 2 | `codex`（OpenAI Codex CLI） | Reviewer #2：方法学 / 符号 / 实验证据链 | 是否已安装并登录？ |
| 3 | `dsh`（DeepSeek Harness CLI） | 主笔撰稿：撰稿与返修 | 是否已配置 `DEEPSEEK_API_KEY`？ |

你也可以自己先跑一遍自检：

```bash
python3 ~/.gemini/config/skills/review/scripts/run_cli_agent.py --doctor
# Windows: python "$env:USERPROFILE\.gemini\config\skills\review\scripts\run_cli_agent.py" --doctor
```

输出示例：

```text
| # | 引擎 | 承担角色 | 可执行文件 | 模型 | 接口 / 密钥 | 状态 |
| 1 | Claude CLI | Reviewer #1 ... | C:\Users\me\.local\bin\claude.exe | claude-opus-5-5 (medium) | 官方默认 / 未填 key | ✅ 已就绪 |
| 2 | Codex CLI  | Reviewer #2 ... | C:\Users\me\...\codex.exe        | gpt-6.2-astra (high)    | 官方默认 / 未填 key | ✅ 已就绪 |
| 3 | DSH        | 主笔撰稿 ...   | C:\Users\me\AppData\Roaming\npm\dsh.cmd | deepseek-flash (high) | 官方默认 / 未填 key | ✅ 已就绪 |

ENGINE_STATUS claude=ok codex=ok dsh=ok
```

### 三种补齐方式

- **A. 已装好并登录** → 确认「已完成」即可，不用填 URL / KEY。
- **B. 自填 Base URL + API Key**（中转站、代理、自建网关）→ 运行 `--init-config`，编辑 `config/engines.local.json`：

  ```json
  {
    "engines": {
      "claude": { "base_url": "https://your-proxy.example.com",    "api_key": "sk-xxxx", "model": "claude-opus-5-5" },
      "codex":  { "base_url": "https://your-proxy.example.com/v1", "api_key": "sk-xxxx", "model": "gpt-6.2-astra" },
      "dsh":    { "base_url": "https://api.deepseek.com",          "api_key": "sk-xxxx" }
    }
  }
  ```

  Key 只保存在本机，`engines.local.json` 已被 `.gitignore` 排除；汇报时只显示掩码（`sk-t…cdef`）。

- **C. 环境变量** → `ANTHROPIC_BASE_URL` / `ANTHROPIC_AUTH_TOKEN`、`OPENAI_BASE_URL` / `OPENAI_API_KEY`、`DEEPSEEK_BASE_URL` / `DEEPSEEK_API_KEY`，配置文件里 `api_key` 留空即可。

改完用 `--doctor --probe` 复测一次（会发一个「只回复 OK」的极小请求，消耗极少量额度），三个引擎全绿才进入阶段 1。
逐项图文说明、字段含义与排错表见 [`skills/review/references/engine-setup.md`](skills/review/references/engine-setup.md)。

---

## 🎯 日常触发示例

- **完整 8 步标准会审**：
  > `评审：帮我撰写一篇关于多模态遥感图像融合的 Method 章节，核心思路是……`
- **快速 5 步轻量会审**：
  > `轻量评审：帮我润色并重构下面这段英文 Abstract……`
- **用于非科研工程任务**：
  > `评审（通用模式）：帮我设计并重构当前项目的鉴权模块`
- **重新配置引擎**：
  > `重新配置引擎`（会重跑阶段 0，只改你指定的那一项）

---

## 📁 仓库结构

```text
AgyCouncil/
├── README.md                            # 简体中文说明（本文件）
├── README_EN.md                         # English README
├── LICENSE
├── .gitignore
├── install.ps1                          # Windows 安装脚本（含配置模板生成）
├── install.sh                           # macOS / Linux 安装脚本
├── rules/
│   └── review-shortcut.md               # 中文关键词「评审 / 轻量评审」路由规则
└── skills/
    └── review/
        ├── SKILL.md                     # Swarm 编排核心指令（阶段 0 配置 + 8 步 / 5 步 / 短路）
        ├── config/
        │   └── engines.example.json     # 引擎配置模板（复制为 engines.local.json 后填写）
        ├── references/
        │   ├── prompts.md               # 隔离式科研写作角色提示词库与红线
        │   └── engine-setup.md          # 阶段 0 配套：三引擎配置与排错指南
        └── scripts/
            └── run_cli_agent.py         # UTF-8 并发桥接器 + --doctor / --init-config
```

---

## 📄 License

[MIT](LICENSE)
