# 47 天学习路线

按原学习总控窗口整理；以下是计划，实际进度见仓库首页。前期以原生 Python、模型 SDK 和基础库实现核心逻辑。

## 模块 01：LLM 应用基础

(P0 · Day 1–4 · 4 天)

**目标：** 独立封装模型 API，掌握消息结构、请求参数、上下文和结构化输出，建立后续所有模块共用的模型调用层。

| Day | 当天知识点 | 亲手实现的代码与功能 | 运行效果与验收 |
|--------|--------|--------|--------|
| **1** | API、SDK、环境变量、请求响应、模型参数 | `llm/client.py`：封装 `LLMClient`，读取 API Key、发送请求、返回文本 | 命令行连续提问；能够解释请求、响应和鉴权失败原因 |
| **2** | Messages、system / user / assistant、Prompt、上下文 | `llm/chat.py`：维护对话消息列表，支持多轮聊天和 `reset` | 连续提问时记得之前的信息；重置后对话状态清空 |
| **3** | Token、上下文窗口、用量统计、流式输出、超时与重试 | `llm/stream.py`、`llm/usage.py`：流式打印、统计用量、封装请求异常处理 | 正常流式输出；超时可控；重试有上限，不无限请求 |
| **4** | JSON Schema、结构化输出、Pydantic、配置与测试 | `llm/structured.py`、`config.py`、`tests/test_llm.py`：生成结构化任务对象 | 输入自然语言能得到合法字段；错误格式被识别；Mock 测试通过 |

阶段交付：可复用的原生 LLM 客户端，后续所有 Agent 功能统一调用它。

## 模块 02：Tool Calling

(P0 · Day 5–9 · 5 天)

**目标：** 不依赖 Agent 框架，实现工具定义、发现、参数校验、分发执行和结果返回。

| Day | 当天知识点 | 亲手实现的代码与功能 | 运行效果与验收 |
|--------|--------|--------|--------|
| **5** | Function Calling、Tool Schema、函数与工具描述 | `tools/definitions.py`：定义计算器、时间查询等工具的 JSON Schema | 能查看每个工具的名称、用途及参数要求 |
| **6** | 工具注册、函数映射、`*args/**kwargs`、类型检查 | `tools/registry.py`：实现 `ToolRegistry`，注册、查找和执行工具 | 按工具名调用对应 Python 函数；未知工具能正确报错 |
| **7** | 参数解析、Pydantic 校验、异常隔离、执行结果封装 | `tools/executor.py`：处理缺失参数、错误类型、运行异常 | 非法参数不会直接让主程序崩溃；返回标准化错误对象 |
| **8** | LLM 调用工具、`call_id`、工具结果回传、多工具调用 | `tools/tool_chat.py`：将模型、注册表和执行器连接起来 | 输入“计算 25×18”，模型可以选择计算器，收到结果后生成回答 |
| **9** | 工具权限、文件读写边界、超时、日志、单元测试 | `tools/file_tools.py`、`tests/test_tools.py`：实现受控文件查询与保存 | 能读取指定项目目录的文件；越界路径和非法参数被拒绝 |

**阶段交付：** 一个真正可扩展的 Python Tool Calling 系统，而不是把所有工具写进一堆 `if/else`。

## 模块 03：Agent 核心循环

(P0 · Day 10–15 · 6 天)

**目标：** 真正实现 Agent 最关键的功能：模型能够根据当前状态决定下一步行动，观察结果，再继续执行，直至完成任务或触发终止条件。

| Day | 当天知识点 | 亲手实现的代码与功能 | 运行效果与验收 |
|--------|--------|--------|--------|
| **10** | Agent 与 Chatbot 区别、ReAct、行动-观察循环 | `agent/state.py`、`agent/loop.py`：定义状态对象，实现最小 Agent 循环 | 能连续完成“模型决策→工具调用→观察结果→再次决策” |
| **11** | 多步工具调用、连续状态更新、执行轨迹 | 扩展 `agent/loop.py`，新增 `agent/trace.py` | 输入“读取数据后计算总和”，Agent 能按正确顺序调用多个工具 |
| **12** | 终止条件、最大步数、无效动作、重复调用检测 | `agent/stop.py`：加入循环终止器与重复调用防护 | 故意制造重复工具调用，Agent 不会陷入无限循环 |
| **13** | 错误恢复、重试策略、异常分类、失败反馈 | `agent/recovery.py`：区分可重试和不可重试错误 | 工具偶发失败后能恢复；权限拒绝等错误不会无意义地重复重试 |
| **14** | 日志系统、Trace、运行指标、分层架构 | `agent/runner.py`、`utils/logger.py`：重构 Agent，记录模型步骤与工具轨迹 | 能根据日志定位某一步为什么失败，而不依赖大量临时 `print` |
| **15** | Agent 综合联调、CLI、Mock、集成测试 | `main.py`、`tests/test_agent.py`：实现交互式命令行 Agent | 完成包含至少 3 个依赖步骤的任务；正常、失败和超限场景均有测试 |

**阶段交付：** 你已经拥有一个完全手写的 ReAct Agent。即使暂时不知道 LangGraph，也能解释 Agent 为什么会不断执行、如何退出、失败后如何继续。

## 模块 04：Planning

(P0 · Day 16–20 · 5 天)

**目标：** 从即时决策的 Agent 升级为能够处理较复杂任务的规划型 Agent。

| Day | 当天知识点 | 亲手实现的代码与功能 | 运行效果与验收 |
|--------|--------|--------|--------|
| **16** | 任务分解、Plan、子任务、依赖关系 | `planning/planner.py`：将复杂用户目标转换成结构化步骤 | 输入“整理三篇论文”，得到明确、有顺序且可执行的计划 |
| **17** | Plan-and-Execute、计划状态、步骤执行 | `planning/executor.py`：按计划调用现有 Agent，更新各步骤状态 | 能展示 pending / running / completed / failed；按依赖执行 |
| **18** | Reflection、结果检查、错误分析、有限次修正 | `planning/reflection.py`：对执行结果进行检查并提出修正建议 | 故意提供不完整结果，系统能发现问题并尝试修正，而非直接宣布成功 |
| **19** | Replanning、动态计划、依赖调整 | `planning/replanner.py`：任务失败或出现新信息时重建剩余计划 | 某个数据来源不可用时，能选择替代路径，并保持已完成成果 |
| **20** | 规划策略比较、失败案例、计划成本 | `planning/bench.py`：比较直接 ReAct 和 Plan-and-Execute | 用同一组任务比较完成率、步数和 Token 消耗，生成对比结果 |

**阶段交付：** 一个具备任务分解、步骤跟踪、结果检查和动态重规划能力的 Agent。

## 模块 05：Memory

(P0 · Day 21–24 · 4 天)

**目标：** 区分对话历史、当前任务状态和长期记忆，自己解决上下文存储和长度管理问题。

| Day | 当天知识点 | 亲手实现的代码与功能 | 运行效果与验收 |
|--------|--------|--------|--------|
| **21** | 对话状态、Session、短期记忆、状态隔离 | `memory/session.py`：为不同 `session_id` 保存独立聊天记录 | 两个会话互不串话；同一会话能延续先前上下文 |
| **22** | 长期记忆、SQLite、CRUD、时间戳、记忆检索 | `memory/store.py`：实现 SQLite 记忆存储 | 重启程序仍能读回已保存信息；支持更新与删除 |
| **23** | 上下文压缩、Summarization、Token Budget | `memory/compressor.py`：摘要旧消息、保留关键任务状态 | 长会话触发压缩；关键约束在压缩后仍可通过测试验证 |
| **24** | 记忆选择、冲突处理、过期信息、检索策略 | `memory/manager.py`：整合短期和长期记忆、添加记忆优先级 | 旧信息被更新后不继续使用过期版本；无关记忆不会全部进入 Prompt |

**阶段交付：** 一个支持会话隔离、持久化存储、长上下文压缩和有选择性记忆读取的 Agent。

## 模块 06：RAG

(P1 · Day 25–29 · 5 天)

**目标：** 让 Agent 能查询本地知识，而不仅依赖模型已有知识。先亲手实现检索逻辑，再引入专业检索库。

| Day | 当天知识点 | 亲手实现的代码与功能 | 运行效果与验收 |
|--------|--------|--------|--------|
| **25** | 文档读取、Chunk、Overlap、元数据 | `rag/loader.py`、`rag/chunker.py`：读取 TXT、Markdown、PDF，按规则切分文本并保留来源 | 一份论文可以被切成多个 Chunk；每块能够追溯原始文件及页码（如适用） |
| **26** | Embedding、余弦相似度、向量检索 | `rag/embeddings.py`、`rag/retriever.py`：生成向量，手写相似度与 Top-K 检索 | 输入问题，能返回语义相关的文本片段，并通过人工标注的小测试集 |
| **27** | FAISS、向量索引、持久化、增量更新 | `rag/vector_store.py`：整合 FAISS，保存索引，维护文档 ID 映射 | 重启程序无需重新计算全部向量；修改文档后可以更新索引 |
| **28** | Rerank、检索质量、引用、幻觉控制 | `rag/reranker.py`、`rag/answerer.py`：重排候选片段，生成带引用的回答 | 回答包含可核查的来源；证据不足时明确表示无法确定 |
| **29** | Agentic RAG、查询改写、多轮检索 | `rag/rag_tools.py`、`rag/agentic_rag.py`：把检索封装为工具，由 Agent 按需选择检索或改写查询 | 输入复杂问题，Agent 能执行一次或多次必要检索；同时有最大检索次数限制 |

**阶段交付：** 可以读取和检索本地科研文献的 Agent。

这里会强调一个关键区别：RAG 是一种知识获取方式，Agentic RAG 则允许 Agent 决定**是否检索、如何检索、何时再次检索**。

## 模块 07：Workflow & Framework

(P1 · Day 30–34 · 5 天)

**目标：** 先手写工作流编排，再学习 LangGraph，真正理解框架解决的问题。

| Day | 当天知识点 | 亲手实现的代码与功能 | 运行效果与验收 |
|--------|--------|--------|--------|
| **30** | Workflow、Node、Edge、顺序执行、数据传递 | `workflow/engine.py`：实现节点注册、顺序执行、节点输入输出 | 运行“加载文档→检索→生成总结”，能正确传递状态 |
| **31** | 条件分支、状态机、失败节点、断点恢复 | `workflow/router.py`、`workflow/checkpoint.py`：添加条件路由和 SQLite 检查点 | 某一步执行失败后，可以从合法的检查点恢复，而不必重新执行所有步骤 |
| **32** | `asyncio`、`async/await`、`gather`、并发限制 | `workflow/parallel.py`：实现独立检索任务的并发执行、超时和限流 | 多个独立检索并发完成；能处理单个任务失败，不丢失其他结果 |
| **33** | LangGraph、StateGraph、Node、Edge、Conditional Edge | `workflow/langgraph_app.py`：用 LangGraph 重建之前手写的工作流 | LangGraph 与原生版本完成同一任务，输出结构和步骤语义一致 |
| **34** | Checkpointer、Human-in-the-loop、框架选型 | `workflow/langgraph_agent.py`：加入中断、人工审批与恢复执行 | 敏感写入操作先暂停，得到人工批准后继续；拒绝后不执行写入 |

**阶段交付：** 两个可比较的工作流实现：手写版和 LangGraph 版。

你需要能回答：什么时候适合直接写一个 `while` 循环？什么时候值得引入状态图？

## 模块 08：MCP

(P1 · Day 35–38 · 4 天)

**目标：** 理解 MCP 的 Client/Server 架构，并将自己已经实现的 Python 工具暴露为标准化能力。

| Day | 当天知识点 | 亲手实现的代码与功能 | 运行效果与验收 |
|--------|--------|--------|--------|
| **35** | MCP 架构、Client/Server、Tools、Resources、JSON-RPC | `mcp/server.py`：使用官方 MCP SDK，将计算器和文件检索工具暴露为 MCP Tools | MCP Client 能发现服务端工具，并查看其参数 Schema |
| **36** | MCP Client、能力发现、工具调用、结果转换 | `mcp/client.py`：连接本地 Server，将发现的工具接入既有 `ToolRegistry` | Agent 不修改核心循环，就能调用 MCP Server 提供的工具 |
| **37** | Resources、Prompts、传输方式、权限边界 | `mcp/resources.py`、`mcp/security.py`：提供只读科研资料 Resource，加入权限检查 | 能读取允许的资源；访问不允许的路径或调用高风险工具时被阻止 |
| **38** | 多 Server 集成、连接异常、标准化工具适配 | `mcp/manager.py`：统一管理多个 MCP Server 的连接与能力 | 同时连接两个本地 Server；某个 Server 离线时能隔离错误并记录原因 |

**阶段交付：** 一个能调用自己编写的 MCP Server 的 Agent，以及可以独立运行的 MCP 服务端。

## 模块 09：Evaluation

(P0 · Day 39–43 · 5 天)

**目标：** 从“感觉 Agent 做得不错”转向有测试数据、有指标、有实验记录的工程和科研评测。

| Day | 当天知识点 | 亲手实现的代码与功能 | 运行效果与验收 |
|--------|--------|--------|--------|
| **39** | Benchmark、测试集、任务成功标准、可复现性 | `eval/dataset.py`、`eval/cases.jsonl`：编写标准任务集、期望行为和 Mock 工具响应 | 至少 30 个覆盖正常、异常、多步场景的测试任务；每个任务有可判定标准 |
| **40** | 任务成功率、工具调用正确率、Trace 分析 | `eval/metrics.py`、`eval/trace_eval.py`：实现确定性指标计算 | 自动生成成功率、工具参数正确率、失败类别；能区分任务正确和工具调用正确 |
| **41** | 延迟、Token 成本、重试次数、可观测性 | `eval/profiler.py`：采集运行时长、Token 用量、重试次数、估算成本 | 同一组任务得到完整资源消耗报告；价格缺失时不会伪造成本 |
| **42** | LLM-as-Judge、RAG 评估、人工评价、评分偏差 | `eval/judge.py`、`eval/rag_eval.py`：为开放式回答加入评分规则和证据核对 | 在人工标注样例上检查评分一致性；不能只凭模型自评就断定任务成功 |
| **43** | A/B 对比、消融实验、重复运行、误差分析 | `eval/experiment.py`、`eval/report.py`：比较不同 Agent 配置 | 输出 ReAct / Planning 等策略的指标对比，并记录失败案例及实验条件 |

**阶段交付：** 一个独立的 Agent Benchmark 与评测系统。后续做科研时，你已经具备实验数据采集和方法对比的基础能力。

## 模块 10：Multi-Agent 与科研

(P2 · Day 44–47 · 4 天)

**目标：** 理解多 Agent 协作机制，并完成一个具备科研实验基本形式的原型。

| Day | 当天知识点 | 亲手实现的代码与功能 | 运行效果与验收 |
|--------|--------|--------|--------|
| **44** | Multi-Agent、角色分工、消息传递、共享状态 | `multi_agent/agents.py`：实现 Researcher、Writer、Reviewer 三种角色 | 三个角色能按明确职责协作；每次任务交接有结构化消息 |
| **45** | Supervisor、任务分配、协作终止、冲突处理 | `multi_agent/supervisor.py`：实现任务调度、结果汇总和循环限制 | 复杂任务可分配给多个 Agent；不会无限互相讨论或反复委派 |
| **46** | Agent 经典论文、方法复现、实验变量 | `research/ablation.py`：实现可配置实验，开关 Planning、Memory、Reflection、Multi-Agent | 在相同测试集与模型条件下，能够比较不同功能组合的表现 |
| **47** | 实验设计、结果分析、误差归因、技术文档 | `research/run_experiment.py`、`research/report.md`：运行完整实验，生成实验表格与报告 | 形成包含研究问题、基线、实验设置、结果、局限及复现步骤的技术报告 |

**最终交付：** 一套完整、可扩展、可复现、可评测的 Agent 工程系统，以及一个小型 Agent 科研实验项目。

---
