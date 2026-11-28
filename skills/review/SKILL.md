---
name: review
description: >-
  当用户对任务要求进行「评审」（标准 8 步完整会审）或「轻量评审」（快速 5 步会审）时激活本技能。自动拉起内置 Swarm，串联本机 Claude Opus 5.5 (medium)、Codex GPT-6.2-Astra (high) 与内置 Gemini Carbon/Hydrogen/Neon (medium) 及 DeepSeek V4.1 Flash (high) 完成多模型会审、汇总、撰稿与终审定稿（默认科研写作提示词，仅激活时生效）。
---

# 多模型会审技能（触发词：「评审」/「轻量评审」）

本技能显式授权并要求你在激活时**直接调用 `swarm` 工具**（无需用户额外输入 `/swarm`）。
**严格隔离原则**：所有科研写作专属提示词仅存放在本技能目录内，仅在用户以「评审」或「轻量评审」触发本技能时按需读取并注入当次调用，**绝不影响平时任何其他工作**。

---

## 1. 触发词与模式自动匹配

- 用户说 **「评审」**（如“评审：帮我写…”、“对这份方案做评审”）→ 启动 **标准模式（完整 8 步，含全票 PASS 自动短路）**。
- 用户说 **「轻量评审」**（如“轻量评审：…”、“轻量评审一下这段…”）→ 启动 **轻量模式（Fast-Track 5 步，跳过阶段 2–3 的副主编初汇与二次方案复评，直接由 Neon 定案进入撰稿，且同样保留阶段 6 全票 PASS 短路）**。
- **领域（Domain）**：默认为 **`academic`（科研写作模式）**；仅当用户明确说明本次为非科研任务（如纯软件工程代码开发）时切为 `--domain general`。

### 启动前并行必读
1. `~/.gemini/antigravity/builtin/skills/native_swarm/SKILL.md`
2. `~/.gemini/antigravity/builtin/skills/swarm_pane/SKILL.md`
3. `~/.gemini/config/skills/review/references/prompts.md`

### 路径约定
- CLI 桥接脚本：`~/.gemini/config/skills/review/scripts/run_cli_agent.py`
- 临时交换目录：`<appDataDir>/brain/<conversation-id>/scratch/council/`

---

## 2. 角色、模型与科研审稿分工（严格锁定）

| Swarm 成员名 | 绑定模型 / 调用方式 | 科研写作角色（详见 `references/prompts.md`） |
|---|---|---|
| `rev-carbon` | 内置 Swarm：`model: "gemini-4-carbon-medium"` | **Reviewer #3**：篇章宏观架构、详略配比、读者认知负荷与防幻觉稽核（参与阶段 1、3、6；阶段 3/6 末行必带 `[VERDICT: PASS]` 或 `[VERDICT: REVISE]`） |
| `cli-panel` | 内置 Swarm，终端调用 `run_cli_agent.py --target panel` | 并发调用 **Reviewer #1（Claude `claude-opus-5-5` `medium`：论证链、创新边界与学术文风）** + **Reviewer #2（Codex `gpt-6.2-astra` `high`：方法学严密性、公式符号与实验证据链）** |
| `syn-hydrogen` | 内置 Swarm：`model: "gemini-4-hydrogen-medium"` | **副主编（Associate Editor）**：阶段 2 整合三方初审意见、消解分歧，产出《初版写作方案 `plan_v1.md`》（**「轻量评审」模式下无需添加该成员**） |
| `lead-neon` | 内置 Swarm：`model: "gemini-4-neon-medium"` | **总主编（Editor-in-Chief）**：阶段 4 拍板《终版写作方案 `plan_final.md`》、阶段 7 签发《逐条返修单 `fix_spec.md`》、阶段 8 终审并**亲自精修润色定稿** |
| `dsh-exec` | 内置 Swarm，终端调用 `run_cli_agent.py --target dsh` | **主笔撰稿人（Lead Author，DSH `deepseek-flash` = DeepSeek V4.1 Flash `high`）**：阶段 5 撰写完整学术初稿、阶段 7 按返修单逐条修订 |
| `monitor` | 内置 Swarm（加载 `swarm_monitor`） | 监控留言板防卡死 |

> **向内置 Swarm 成员下发 brief 时的必带提示词**：按 `references/prompts.md` 将对应的共享科研红线（零捏造文献/数据、去 AI 腔、符号统一）及该成员的角色职责直接写进各自的 brief 中。

---

## 3. 执行流水线与全票短路机制（Early-Exit）

### 启动回合（Turn 1）
1. 将用户任务及原始素材路径写入 `<scratch>/council/task.md`。
2. 调用 `swarm` 设置标题并添加成员（「评审」标准模式 6 人；「轻量评审」跳过 `syn-hydrogen` 共 5 人）：
   - `rev-carbon` 与 `cli-panel` 立即执行**阶段 1（三方独立初审）**；`cli-panel` 运行：
     ```powershell
     python "~/.gemini/config/skills/review/scripts/run_cli_agent.py" --target panel --stage s1_review --prompt-file "<scratch>/council/task.md" --out-file "<scratch>/council/s1_panel.md"
     ```
   - 其余成员（`syn-hydrogen`、`lead-neon`、`dsh-exec`）在 brief 中明确先保持等待，被 `@名字` 点名后再执行。
3. 写入 `<appDataDir>/brain/<conversation-id>/.system_generated/swarm/plan.json`。
4. 向用户简短告知已启动「评审」（标准 8 步）或「轻量评审」（快速 5 步）Swarm，独占一行附上 `open_board` 后结束本回合。

### 阶段流转与短路判据

1. **阶段 1 完成 → 分流**：
   - **「轻量评审」模式**：直接跳至**阶段 4**，唤醒 `@lead-neon` 汇总三方初审意见，直接产出 `<scratch>/council/plan_final.md`。
   - **「评审」标准模式**：进入**阶段 2**，唤醒 `@syn-hydrogen` 汇总三方初审意见（引用 `#seq` 与 `s1_panel.md`），产出 `<scratch>/council/plan_v1.md`。

2. **阶段 2 → 阶段 3（三方复评初版方案）**：
   - 组装 `<scratch>/council/s3_input.md`（含原始任务 + `plan_v1.md`），同时唤醒 `@rev-carbon` 与 `@cli-panel`（`--stage s3_plan_eval`）独立复评，末尾均须输出 `[VERDICT: PASS]` 或 `[VERDICT: REVISE]`。

3. **阶段 3 → 阶段 4（Neon 敲定最终方案 · 含短路）**：
   - **全票通过短路**：若 `cli-panel` 输出 `panel_all_pass=true` **且** `rev-carbon` 为 `[VERDICT: PASS]`，告知 `@lead-neon` 全票通过无需大改，快速定稿生成 `plan_final.md`；否则由 `@lead-neon` 吸收各方 `REVISE` 条目重整敲定 `plan_final.md`。

4. **阶段 4 → 阶段 5（DeepSeek V4.1 Flash High 首轮撰稿）**：
   - 组装 `<scratch>/council/s5_input.md`（原始任务/素材 + `plan_final.md`），唤醒 `@dsh-exec` 运行：
     ```powershell
     python "~/.gemini/config/skills/review/scripts/run_cli_agent.py" --target dsh --stage s5_draft --prompt-file "<scratch>/council/s5_input.md" --out-file "<scratch>/council/draft_v1.md"
     ```
     （若任务要求直接读写工作区文件，额外加上 `--write --cwd "<工作区路径>"`。）

5. **阶段 5 → 阶段 6（三方同行审稿验收）**：
   - 组装 `<scratch>/council/s6_input.md`（`plan_final.md` + `draft_v1.md`），同时唤醒 `@rev-carbon` 与 `@cli-panel`（`--stage s6_manuscript_review`）严格审稿并给出 `[VERDICT: PASS]` 或 `[VERDICT: REVISE]`。

6. **阶段 6 → 阶段 7 或短路直通阶段 8**：
   - **全票通过短路**：若三位审稿人**全部给出 `[VERDICT: PASS]`**，**直接跳过阶段 7（无需再打回 DeepSeek 二修）**，带着微调建议直通**阶段 8** 交 `@lead-neon` 润色收口！
   - **存在 `REVISE` 时走阶段 7**：
     1. 唤醒 `@lead-neon` 汇总三方审稿意见，签发去重、无冲突的《逐条返修单 `fix_spec.md`》；
     2. 组装 `<scratch>/council/s7_input.md`（`fix_spec.md` + `draft_v1.md`），唤醒 `@dsh-exec` 运行 `--target dsh --stage s7_revise` 产出修订全文 `<scratch>/council/draft_v2.md`。

7. **阶段 8（Neon 主编终审与亲自精修定稿）**：
   - 唤醒 `@lead-neon` 审阅最新文稿（短路时为 `draft_v1.md`，正常二修后为 `draft_v2.md`）：消除任何残留 AI 套话、核对符号与占位符规范，**由 `lead-neon` 直接动手完成最后精修**，写入 `<scratch>/council/final_deliverable.md`（若用户指定了目标文件路径，同步写入），并发送 `@coordinator [done]`。

---

## 4. 交付与极简流程汇报规范

1. 先在留言板发一行不带 `@` 的 `[done] 多模型会审流水线已完成`，让 `monitor` 静默。
2. 向用户完整呈现 **`lead-neon` 终审精修后的定稿内容**（或已落盘的文件链接）。
3. **极简流程说明**（严格控制在 3~5 行以内）：
   - 一行箭头展示实际走过的路径（标明「评审 / 轻量评审」及是否触发「全票 PASS 短路」）；
   - 2~3 条一句话列出审稿过程中抓出并修正的最关键问题，不贴冗长中间过程。
4. 末尾附一行 `open_board` 链接供用户随时查阅完整审稿记录。
