# 引擎配置指南（阶段 0 配套说明）

> 本文件只在用户需要补齐 `claude` / `codex` / `dsh` 三个引擎配置时读取，**不参与**任何日常对话，也不会被写入全局配置。

AgyCouncil 安装脚本只做一件事：把 `skills/review` 与 `rules/review-shortcut.md` 复制到 `~/.gemini/config/`。
**它不会、也无法替用户决定用哪个模型、用哪个账号、走哪个接口**——这三件事必须由用户本人确认或填写。

---

## 1. 三个引擎分别需要什么

| 引擎 | 承担角色 | 用户需要准备 |
|---|---|---|
| `claude`（Claude Code CLI） | Reviewer #1：论证链、创新边界、学术文风 | 可执行文件 + 已登录账号，或 `ANTHROPIC_API_KEY` / `ANTHROPIC_BASE_URL` |
| `codex`（OpenAI Codex CLI） | Reviewer #2：方法学、形式化符号、实验证据链 | 可执行文件 + 已登录账号，或 `OPENAI_API_KEY` / `OPENAI_BASE_URL` |
| `dsh`（DeepSeek Harness CLI） | 主笔撰稿：阶段 5 撰稿、阶段 7 返修 | 可执行文件 + `DEEPSEEK_API_KEY`（模型由 DSH profile 决定） |

三者缺一不可。任缺一项时流水线无法完整跑通，只能在用户同意后降级（见第 4 节）。

---

## 2. 先自检，再决定要不要填 URL / KEY

```powershell
# Windows
python "$env:USERPROFILE\.gemini\config\skills\review\scripts\run_cli_agent.py" --doctor
```

```bash
# macOS / Linux
python3 ~/.gemini/config/skills/review/scripts/run_cli_agent.py --doctor
```

输出是一张表，逐引擎给出：可执行文件是否找到、模型名、接口与密钥来源、状态。
末尾的 `ENGINE_STATUS claude=ok codex=needs_attention dsh=ok` 是给调度方判断用的机读行。

- **全部 `ok`** → 直接进入阶段 1，无需任何填写。
- **存在 `needs_attention`** → 按下面三种方式之一补齐，然后加 `--probe` 复测：
  真实发一次极小请求，会消耗极少量额度，但能确认 Key、Base URL、模型名三者真正可用。

---

## 3. 三种补齐方式（任选其一）

### 方式 A：你已经装好并登录了 CLI（最省事）

| 引擎 | 验证方法 |
|---|---|
| `claude` | 终端执行 `claude --version`，能正常回答即已登录 |
| `codex` | 终端执行 `codex --version`，且此前执行过登录流程 |
| `dsh` | 终端执行 `dsh --version`，且 `DEEPSEEK_API_KEY` 已生效 |

只要 `--doctor` 能定位到可执行文件，就视为可用；**不需要**再填 Key。

### 方式 B：自填 Base URL + API Key（第三方代理 / 中转 / 自建网关）

1. 生成配置文件（已存在则不会覆盖）：

   ```bash
   python3 ~/.gemini/config/skills/review/scripts/run_cli_agent.py --init-config
   # 生成 ~/.gemini/config/skills/review/config/engines.local.json
   ```

2. 编辑该文件，只改对应引擎的 `base_url` 与 `api_key`：

   ```json
   {
     "engines": {
       "claude": {
         "base_url": "https://your-proxy.example.com",
         "api_key": "sk-xxxxxxxx",
         "model": "claude-opus-5-5"
       },
       "codex": {
         "base_url": "https://your-proxy.example.com/v1",
         "api_key": "sk-xxxxxxxx",
         "model": "gpt-6.2-astra"
       },
       "dsh": {
         "base_url": "https://api.deepseek.com",
         "api_key": "sk-xxxxxxxx"
       }
     }
   }
   ```

3. 复测：`run_cli_agent.py --doctor --probe`

> 脚本会把配置翻译成对应环境变量再启动 CLI：
> `claude` → `ANTHROPIC_BASE_URL` / `ANTHROPIC_AUTH_TOKEN`；`codex` → `OPENAI_BASE_URL` / `OPENAI_API_KEY`；`dsh` → `DEEPSEEK_BASE_URL` / `DEEPSEEK_API_KEY`。
> 因此只需填 `base_url` + `api_key`，无需改动 CLI 自身的任何全局配置。

### 方式 C：用环境变量（不想把 Key 落盘）

```powershell
$env:ANTHROPIC_BASE_URL   = "https://your-proxy.example.com"
$env:ANTHROPIC_AUTH_TOKEN = "sk-xxxxxxxx"
$env:OPENAI_BASE_URL      = "https://your-proxy.example.com/v1"
$env:OPENAI_API_KEY       = "sk-xxxxxxxx"
$env:DEEPSEEK_API_KEY     = "sk-xxxxxxxx"
```

`engines.local.json` 中 `api_key` 留空、`api_key_env` 保留变量名即可，脚本按 `api_key` → `api_key_env` → 该引擎默认变量 的顺序取第一个非空值。

---

## 4. 配置不全时的降级规则（需用户明确同意）

| 缺失引擎 | 降级方案 | 影响 |
|---|---|---|
| `claude` | 由内置 Gemini Carbon 兼任 Reviewer #1 | 失去异构视角，论证类意见同源 |
| `codex` | 由内置 Gemini Hydrogen 兼任 Reviewer #2 | 公式/实验类核查力度下降 |
| `dsh` | 改由内置 Gemini Neon 直接撰稿 | 正文长度与信息密度通常下降，且主编终审与主笔同模型 |

降级必须在最终汇报的流程说明里注明「本轮 X 引擎未配置，已按用户同意降级」，不得静默替换。

---

## 5. 常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| `未安装 / 路径未找到` | 不在 PATH，或装在非标准位置 | 在 `bin` 填绝对路径，或用方式 B/C |
| `--doctor` 全绿但 `--probe` 失败 | Key 失效、Base URL 少了 `/v1`、模型名不被该端点支持 | 核对三者的组合，注意中转站的模型别名 |
| 输出 `[claude error exit=...]` | CLI 参数不被当前版本支持 | 升级 CLI，或把 `effort` 置空、`model` 改成账号实际可用的模型 |
| 中文乱码 | 终端编码不是 UTF-8 | 脚本已强制 `PYTHONUTF8=1`，仍乱码请用 PowerShell 7 / Windows Terminal |
| 改了配置不生效 | 改的是 `engines.example.json` | 只认 `engines.local.json` |

---

## 6. 安全提醒

- `config/engines.local.json` 已被 `.gitignore` 排除，**不要**手动 `git add -f`。
- 汇报配置结果时只显示掩码（脚本默认输出形如 `sk-t…cdef`），不得回显完整 Key。
- 若 Key 曾误提交到公开仓库，立即在服务商后台轮换。
