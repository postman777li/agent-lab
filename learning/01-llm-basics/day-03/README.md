# Day 3：Token、流式输出与健壮性

[上一天](../day-02/README.md) · [返回模块目录](../README.md) · [下一天](../day-04/README.md)

状态：已完成（用户确认）。根据模块一窗口 Day 3 讲解整理，代码链接指向当前累计版本。

## 1. 今天新增的三个能力

- **Streaming**：边接收文本片段，边显示。
- **Usage**：记录 API 返回的 Token 用量。
- **Timeout 与 Retry**：网络失败时可控地等待、有限重试，避免无限请求与重复输出。

```text
main.py
    → ChatSession.send_stream()
    → LLMStreamer.stream()
    → LLMClient.create_stream()
    → SDK 事件流
    → 文本片段逐层 yield 给 main.py
    → 终止事件里的 usage 交给 UsageTracker
```

## 2. Streaming 与 SSE：返回一串事件

非流式调用等待完整响应后一次性展示；流式调用接收一串事件，文本产生一部分就显示一部分。它让用户更早看到输出，**不保证模型推理本身更快**。

当前代码打开流式模式：

```python
return self.client.responses.create(
    model=self.model,
    input=input_data,
    stream=True,
)
```

SSE（Server-Sent Events）是服务端通过 HTTP 持续发送事件的一种机制。SDK 将底层事件转换为 Python 可以迭代的对象；业务代码主要检查事件类型，不必自己解析网络字节。

本项目处理的是 Responses 风格事件，不能直接套用到采用不同事件格式的接口：

| 事件 | 含义 | 本项目如何处理 |
| --- | --- | --- |
| `response.created` | 响应已创建 | 无需输出文本 |
| `response.in_progress` | 生成中 | 无需输出文本 |
| `response.output_text.delta` | 一段新增文本 | 读取 `event.delta` 并 yield |
| `response.completed` | 正常完成 | 读取用量后结束 |
| `response.incomplete` | 未完整生成，例如达到输出上限 | 记录可用用量并报错 |
| `response.failed` | 生成失败 | 记录可用用量并报错 |

**事件流自然结束不等于回答成功。** 如果没有终止事件，当前实现抛出 `StreamInterruptedError`，避免把连接中断误判为完成。

## 3. Iterator、Generator 和 yield

迭代器能够按需逐个提供元素。`for` 会不断获取下一个元素，直到结束。`iter(list)` 可以把列表转换为迭代器。

生成器是实现这种逐步产生数据行为的一种方式：

```python
def pieces():
    yield "你好"
    yield "，世界"

stream = pieces()     # 得到生成器，此时函数体尚未开始执行
first = next(stream)  # 执行到第一个 yield，得到“你好”
second = next(stream) # 从暂停位置继续，得到“，世界”
```

- `return` 结束函数；在生成器里表示停止迭代。
- `yield` 交出当前值并暂停，下次继续执行。
- `Iterator[str]` 表明预期逐个产生字符串，不是一次返回一个完整字符串。
- `list(pieces())` 会消费整个生成器并收集结果，适合测试，但会等到全部生成结束。

当前有两层生成器：`LLMStreamer` 把 SDK 事件转换为文本片段，`ChatSession` 在传递片段的同时维护会话历史。

## 4. 为什么边打印边收集 chunks

```python
chunks = []
for chunk in streamer.stream(self.messages):
    chunks.append(chunk)
    yield chunk

answer = "".join(chunks)
```

外部程序需要马上显示片段，聊天历史则需要最终完整的 assistant 回答。因此既逐段传递，又保留文本用于最后拼接。`"".join(chunks)` 不加分隔符地连接所有字符串。

终端打印：

```python
print(chunk, end="", flush=True)
```

`end=""` 避免每个片段后都换行；`flush=True` 立即刷新输出缓冲区。已经显示到终端的片段不会因会话回滚自动消失。

## 5. Token、上下文窗口与用量

Token 是模型编码和处理文本的单位，不严格等于一个汉字、字符或英文单词。切分取决于模型的 tokenizer，不能用文本长度直接当作准确用量。

上下文窗口限制模型一次可处理的信息量；具体输入、输出和推理预算关系取决于模型。API 调用还涉及计费与延迟，因此需要记录用量，后续评测也会复用。

当前从 API 返回值读取：

| 字段 | 含义 |
| --- | --- |
| `input_tokens` | 本次输入用量，包含实际发送的历史等信息 |
| `output_tokens` | 本次输出用量 |
| `total_tokens` | API 报告的总用量，缺失时以输入加输出作回退 |
| `input_tokens_details.cached_tokens` | 缓存输入用量明细 |
| `output_tokens_details.reasoning_tokens` | 推理用量明细 |

明细通常属于输入或输出的子集，**不能再加一次来计算总量**。具体服务字段含义和支持情况需以实际响应为准。

`UsageTracker.record()` 更新 `last_request` 并累加；`summary()` 返回累计统计；`reset()` 清零。

当前统计是在收到包含 usage 的终止事件时记录，不是数每个文本片段。尚未拿到统计的失败尝试不一定被计入；缺失明细回退为 0 是代码容错，不代表服务端真实消耗必然为 0。当前普通请求和 JSON 请求也未统一计入这个流式统计器，因此它不是完整账单。

## 6. getattr 与 @staticmethod 为什么出现在统计器里

SDK 用量可能是对象，也可能是测试里的字典：

```python
usage.input_tokens
usage["input_tokens"]
```

`_get_value(data, key, default)` 根据类型分别使用 `data.get()` 或 `getattr(data, key, default)`。后者按名称读取对象属性，属性不存在时返回默认值；代码还把字段值为 None 的情况回退到默认值。

`@staticmethod` 表示这个方法不依赖实例状态，不接收 `self`。它只是一个放在类内、供统计逻辑复用的小工具函数。

## 7. Timeout：限制网络等待

当前 SDK 配置为：

```python
OpenAI(..., timeout=30.0, max_retries=0)
```

`timeout` 控制 SDK 的网络等待，超时会触发 `APITimeoutError`。SDK 内部可能按连接、读取等阶段处理超时，**不应把 30 秒理解为整个聊天任务含重试必定在 30 秒内结束**。

`max_retries=0` 关闭 SDK 自动重试，把流式重试交给我们自己实现，避免两层重试相乘。普通请求目前主要做异常转换，未加入同样的业务重试循环。

## 8. Retry：哪些错误值得再次尝试

暂时性网络连接问题、超时、限流和服务内部错误可能恢复；认证错误、权限不足、错误参数通常需要先解决根因。

当前 `RETRYABLE_ERRORS` 包含：

```python
(
    APIConnectionError,
    APITimeoutError,
    RateLimitError,
    InternalServerError,
)
```

再加上本项目的 `StreamInterruptedError`。限流是否能靠等待恢复，需要看具体原因，额度耗尽不能通过无限重试解决。

```python
for attempt in range(self.max_retries + 1):
    ...
```

`max_retries=2` 表示首次失败后最多再试两次，即最多三次尝试。`attempt` 从 0 开始。

等待策略是指数退避加随机抖动：

```python
delay = base_delay * (2 ** attempt) + random.uniform(0, 0.3)
time.sleep(delay)
```

基础间隔为 1 秒时，前两次等待大约是 1 秒、2 秒，另外加少量随机值，使多个客户端不至于同时重试。`time.sleep()` 会阻塞当前线程；异步版本是后续工程内容。

## 9. 为什么输出过文本后不自动重试

假设已经打印“人工智能是一种”，此时从头重试，新请求可能再次输出相同开头，最终出现重复文本；第二次生成也不保证与第一次完全一致。

当前用 `has_output` 区分：

- 尚未产生文本：可对指定异常有限重试。
- 已产生任何非空文本：报告中断，停止自动重试。

`terminal_received` 记录是否收到终止事件。`completed` 则是聊天层的提交标志：只有完整生成并保存 assistant 消息后才设为 True，二者职责不同。

## 10. finally 如何保护历史状态

`ChatSession.send_stream()` 先追加用户消息；只有完整消费事件流、拼接到非空回答后，才追加 assistant 消息。

```python
completed = False
try:
    # 接收片段，拼接并保存完整回答
    ...
    completed = True
finally:
    if not completed:
        self.messages.pop()
```

`finally` 在正常结束、异常传播或生成器被关闭时用于收尾。没有完成就撤销本轮用户消息，避免半截对话进入历史。

**单纯 break 退出外部 for 循环并不保证生成器立刻关闭**；如主动中止消费并保留生成器引用，应显式关闭，不能仅靠垃圾回收期待立即回滚。当前 CLI 正常消费到结束。

## 11. 对应代码与复习要点

- [llm/stream.py](../../../llm/stream.py)：事件处理、终止判断与有限重试。
- [llm/usage.py](../../../llm/usage.py)：兼容对象和字典的用量统计。
- [llm/chat.py](../../../llm/chat.py)：流式聊天和状态提交。
- [llm/client.py](../../../llm/client.py)：创建 SDK 事件流。
- [main.py](../../../main.py)：实时打印与显示用量。

观察逐段输出、用量显示和失败处理时，要能区分“收到片段”“收到完成事件”“完整回答进入历史”。现有流式测试验证了文本提取与用量记录，尚未覆盖全部重试、超时及中断路径；理解设计与自动验证覆盖范围要分开。
