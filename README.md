# AgyCouncil

<p align="center"><img src="assets/banner.jpg" alt="AgyCouncil banner" width="100%"></p>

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

---

## 🔄 工作流全景图

```mermaid
flowchart TD
    U["用户输入: 评审 / 轻量评审"] --> S1["阶段 1 · 三方并行独立初审<br/>Claude Opus 5.5 + Codex 6.2-Astra + Gemini Carbon"]
    S1 -->|轻量评审| S4["阶段 4 · 总主编敲定终版方案<br/>Gemini Neon"]
    S1 -->|标准评审| S2["阶段 2 · 副主编初汇方案<br/>Gemini Hydrogen"]
    S2 --> S3["阶段 3 · 三方并行复评方案<br/>输出 PASS / REVISE"]
    S3 --> S4
    S4 --> S5["阶段 5 · 主笔撰写完整正文<br/>DeepSeek V4.1 Flash (DSH)"]
    S5 --> S6["阶段 6 · 三方并行同行验审<br/>输出 PASS / REVISE"]
    S6 -->|三方全票 PASS 短路| S8["阶段 8 · 总主编终审并亲自精修定稿<br/>Gemini Neon -> 极简汇报 + 交付"]
    S6 -->|存在 REVISE| S7["阶段 7 · Neon 签发返修单 -> DSH 二次修订"]
    S7 --> S8
```

---

## 📁 仓库结构

```text
AgyCouncil/
├── README.md
├── LICENSE
├── .gitignore
├── install.ps1                          # Windows 一键安装脚本
├── rules/
│   └── review-shortcut.md               # 中文关键词「评审 / 轻量评审」路由规则
└── skills/
    └── review/
        ├── SKILL.md                     # Swarm 编排核心指令（8步/5步/短路控制）
        ├── references/
        │   └── prompts.md               # 隔离式科研写作角色提示词库与红线
        └── scripts/
            └── run_cli_agent.py         # UTF-8 并发桥接器（Claude / Codex / DSH）
```

---

## 🛠️ 前置依赖

1. **Google Antigravity**（已启用内置 `swarm` 功能）
2. **Python >= 3.10**
3. **本机已登录并可用的 CLI 工具**：
   - `claude`（Claude Code CLI，支持 `claude-opus-5-5`）
   - `codex`（OpenAI Codex CLI，支持 `gpt-6.2-astra`）
   - `dsh`（DeepSeek Harness CLI，已配置 `DEEPSEEK_API_KEY`）

---

## 🚀 安装与使用

### Windows 一键安装

```powershell
git clone https://github.com/jiusimao/AgyCouncil.git
cd AgyCouncil
.\install.ps1
```

### 手动安装（跨平台通用）

1. 将 `skills/review` 复制到 `~/.gemini/config/skills/review`
2. 将 `rules/review-shortcut.md` 复制到 `~/.gemini/config/rules/review-shortcut.md`
3. 新开一个 Antigravity 对话即可自动发现并生效。

### 日常触发示例

- **完整 8 步标准会审**：
  > `评审：帮我撰写一篇关于多模态遥感图像融合的 Method 章节，核心思路是……`
- **快速 5 步轻量会审**：
  > `轻量评审：帮我润色并重构下面这段英文 Abstract……`
- **用于非科研工程任务**：
  > `评审（通用模式）：帮我设计并重构当前项目的鉴权模块`

---

## 📄 License

[MIT](LICENSE)
