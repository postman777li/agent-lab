# agent-lab

47 天、10 个模块的 LLM Agent 学习项目。以代码实践为主，先用原生 Python、模型 API 和基础库手写核心逻辑，逐步构建可评测的科研助理 Agent。

## 当前进度

**Day 1–4 / 47 已完成；下一模块是 Tool Calling（Day 5–9）。**

| 模块 | 内容 | 学习日 | 优先级 | 状态 |
| --- | --- | --- | --- | --- |
| [01](learning/01-llm-basics/README.md) | LLM 应用基础 | Day 1–4 | P0 | 已完成 |
| [02](learning/02-tool-calling/README.md) | Tool Calling | Day 5–9 | P0 | 待学习 |
| [03](learning/03-agent-loop/README.md) | Agent 核心循环 | Day 10–15 | P0 | 待学习 |
| [04](learning/04-planning/README.md) | Planning | Day 16–20 | P0 | 待学习 |
| [05](learning/05-memory/README.md) | Memory | Day 21–24 | P0 | 待学习 |
| [06](learning/06-rag/README.md) | RAG | Day 25–29 | P1 | 待学习 |
| [07](learning/07-workflow/README.md) | Workflow & Framework | Day 30–34 | P1 | 待学习 |
| [08](learning/08-mcp/README.md) | MCP | Day 35–38 | P1 | 待学习 |
| [09](learning/09-evaluation/README.md) | Evaluation | Day 39–43 | P0 | 待学习 |
| [10](learning/10-multi-agent-research/README.md) | Multi-Agent 与科研 | Day 44–47 | P2 | 待学习 |

详细知识点、代码任务和验收标准见 [47 天路线](learning/ROADMAP.md)。完成状态按用户学习进度记录；当前自动检查范围见下文。

## 目录约定

```text
agent-lab/
├── main.py                 # 当前累计版本的命令行入口
├── config.py               # 模型配置
├── llm/                    # 模块一实际代码；后续模块继续复用
├── tests/                  # 自动测试
├── learning/
│   ├── ROADMAP.md          # 完整每日计划
│   ├── 01-llm-basics/      # 模块说明、Day 1–4 完成记录
│   ├── 02-tool-calling/    # 模块说明、Day 5–9 空白占位
│   └── ...                # 共 10 个模块、47 个 Day 目录
├── .env.example
└── pyproject.toml
```

根目录保留一份持续演进的实现，不按天复制代码。learning/ 记录进度与交接，未完成的每日 README.md 为空文件，用于让 Git 跟踪目录。后续实现 tools/、agent/ 等包时再创建实际代码，避免空壳包干扰依赖导入。

## 安装与运行

需要 Python 3.10+。在仓库根目录执行（Windows PowerShell）：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
Copy-Item .env.example .env
# 编辑 .env，填入自己的 API Key、模型和 Base URL
.\.venv\Scripts\python.exe main.py
```

普通输入进行流式多轮聊天；`/reset` 重置会话，`/extract` 提取结构化任务，`/exit` 退出。

当前实现使用 OpenAI Python SDK 的 Responses API；填写的服务端、模型必须支持相应接口、流式事件与 JSON 模式。默认配置沿用模块一学习代码，运行时需确认账号实际可用的模型及接口。

## 验证

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

现有 6 项离线测试覆盖普通响应解析、空输入、结构化字段校验、错误响应与流式 Token 统计，不调用真实模型。首次整理未验证真实服务兼容性，也未覆盖所有重试、超时和会话恢复路径。

## 后续模块提交

1. 在根目录持续扩展实现及必要测试。
2. 填写对应 day-XX/README.md：知识点、改动文件、运行方式、验证结果、遗留问题。
3. 更新本页和模块 README 的进度，运行相关测试。
4. 审查改动后提交并推送；用 Git 历史记录阶段版本。

`.env`、虚拟环境、Python 缓存和测试缓存不提交。公开仓库仅保留不含真实密钥的配置示例。
