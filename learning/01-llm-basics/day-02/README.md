# Day 2：Messages、Prompt 与多轮对话

[上一天](../day-01/README.md) · [返回模块目录](../README.md) · [下一天](../day-03/README.md)

状态：已完成（用户确认）。根据模块一窗口的 Day 2 讲解整理，代码链接指向 Day 4 累计版本。

## 1. 今天要解决什么

单次调用 `generate("我叫小明")` 之后，再调用 `generate("我叫什么？")`，第二次请求只包含新问题，模型未必知道第一次发生了什么。

本项目采用**由客户端显式保存并重发历史**的方式实现多轮对话。模型表现得像“记住了”，是因为当前输入里包含先前消息；这不是修改模型参数，也不是已经实现了长期记忆。

## 2. Messages：用身份和内容表示对话

一条消息用字典表示，多条按时间排序的消息用列表保存：

```python
messages = [
    {"role": "system", "content": "你是一位 Python 老师。"},
    {"role": "user", "content": "什么是列表？"},
    {"role": "assistant", "content": "列表是有序可变容器。"},
    {"role": "user", "content": "它可以修改吗？"},
]
```

| role | 表示谁 | 在本项目中的作用 |
| --- | --- | --- |
| `system` | 系统设定 | 给出角色、任务规则和回答要求 |
| `user` | 用户 | 提出问题或补充要求 |
| `assistant` | 模型 | 保存之前的回答，使后续输入有连续语境 |

`content` 保存文本。`Dict` 适合描述一条消息的多个字段，`List` 适合保存消息顺序并逐次追加。

Prompt 是发给模型的任务描述、规则和输入等提示内容，不只是某个固定变量名；它可以分布在系统消息和用户消息中。system 消息提供规则，但不能保证模型始终遵守所有要求，重要约束仍需程序检查。

## 3. 多轮聊天逐步发生了什么

第一轮发出：

```python
[
    {"role": "system", "content": "你是友好的助手。"},
    {"role": "user", "content": "我叫小明。"},
]
```

收到“你好，小明！”后，把回答保存为 assistant 消息。第二轮再追加新问题：

```python
[
    {"role": "system", "content": "你是友好的助手。"},
    {"role": "user", "content": "我叫小明。"},
    {"role": "assistant", "content": "你好，小明！"},
    {"role": "user", "content": "我叫什么？"},
]
```

**第二次发送整个列表**，而非只发送“我叫什么？”。模型因此能在本次输入中找到姓名。具体服务可能另有服务端会话机制，但当前代码没有使用，不能依赖服务替我们自动记忆。

## 4. 对话历史与上下文的区别

**历史**是程序保存的聊天记录；**上下文**是模型当前一次调用实际能够看到的信息。

本阶段直接把完整历史发送给模型，两者大体重合。后续可能只发送最近消息、摘要、检索片段或任务状态，保存在程序中的历史就不一定全部进入上下文。

上下文窗口有 Token 容量限制。历史越长，重复发送的输入通常越多，延迟和成本也可能增加。Day 2 尚未实现截断或摘要，后续 Memory 模块会继续处理。

## 5. 为什么分成 LLMClient 与 ChatSession

```text
main.py：接收输入、处理命令、显示结果
    → ChatSession：保存消息与会话状态
    → LLMClient：模型调用、响应解析与异常处理
    → 模型服务
```

`LLMClient` 可以被聊天、结构化提取等不同上层功能复用；`ChatSession` 负责多轮状态，不需要关心 HTTP 细节。

当前公共接口：

| 接口 | 输入 | 输出或效果 |
| --- | --- | --- |
| `client.generate(prompt)` | 单个字符串 | 回答字符串 |
| `client.generate_messages(messages)` | 消息列表 | 回答字符串 |
| `chat.send(user_input)` | 本轮用户输入 | 更新历史并返回回答 |
| `chat.reset()` | 无 | 清空对话并恢复原系统提示词 |

多个入口最终复用 `_request()`，将共同的请求处理逻辑集中起来。保留原 `generate()` 接口，让后续扩展不破坏已有使用方式。

## 6. send() 的执行与失败回滚

核心过程：

```python
self.messages.append({"role": "user", "content": user_input})
try:
    answer = self.client.generate_messages(self.messages)
except Exception:
    self.messages.pop()
    raise

self.messages.append({"role": "assistant", "content": answer})
return answer
```

1. 校验输入是非空字符串。
2. `append()` 把本轮用户消息放到列表末尾。
3. 将完整消息列表交给客户端。
4. 成功时追加 assistant 消息并返回文本。
5. 请求失败时，`pop()` 撤销最后追加的用户消息，再用裸 `raise` 原样重新抛出异常。

这里捕获较宽泛的 `Exception` 是为了清理会话状态，之后仍继续抛出错误，没有吞掉异常。当前同步设计假定同一会话不会被多个调用同时修改。

为什么失败要回滚？否则一次没有回答的用户输入会残留，下次重发时历史就与已完成的轮次不一致。保留干净状态能使重试更可预测。

## 7. reset 为什么保留 system prompt

```python
self.messages.clear()
if self.system_prompt:
    self.messages.append({
        "role": "system",
        "content": self.system_prompt,
    })
```

`clear()` 清空列表中的内容；再添加原来的角色设定。重置后不再发送旧聊天，但助手的初始行为设定仍保留。

这也解释了为什么除了列表，还单独保存 `self.system_prompt`：列表清空后，可以用它恢复设定。此操作只影响当前程序中的会话状态，不表示修改服务端保存策略。

## 8. Python 语法如何服务于聊天

| 语法 | 在代码中的含义 |
| --- | --- |
| `list[dict[str, str]]` | 列表内每个元素预期是字符串键和值组成的字典 |
| `message.get("role")` | 取 role；字段缺失时返回 None，便于统一校验 |
| `role not in {"system", "user", "assistant"}` | 拒绝不支持的角色 |
| `while True` | 持续读取命令行输入 |
| `break` | 退出聊天循环 |
| `continue` | 处理完 reset 后，跳过本轮后续请求 |
| `input(...).strip()` | 读取输入并去掉首尾空白 |

`ChatSession` 必须创建在 `while` 循环外。反复调用同一个实例的 `send()` 才能持续使用 `self.messages`；如果每轮都新建实例，就会丢失前面保存的状态。

## 9. 代码位置、运行与复习

- [llm/chat.py](../../../llm/chat.py)：历史管理、发送、回滚与重置。
- [llm/client.py](../../../llm/client.py)：消息列表校验及请求。
- [main.py](../../../main.py)：命令行交互。

原 Day 2 示例使用 `reset`、`exit`；**当前累计版本命令为 `/reset`、`/exit`**。

运行后先介绍姓名，再追问姓名，最后 `/reset` 后再次提问，可观察历史有无参与请求。模型回答存在随机性，真正应理解的是发送了哪些消息、失败后列表如何变化，而非只看它是否恰好答对一次。

本日没有实现会话持久化、多用户隔离和上下文压缩。程序内保存历史是后续 Memory 的起点。
