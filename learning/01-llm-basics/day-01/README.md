# Day 1：LLM API 与第一个客户端

[返回模块目录](../README.md) · [下一天：Messages 与多轮对话](../day-02/README.md)

状态：已完成（用户确认）。本文根据学习窗口中对 Day 1 的回顾、关于 `__init__.py` 的追问及现有代码整理。当前可读取的窗口记录未包含 Day 1 最初授课正文，因此本页是知识整理，不是原聊天逐字存档。仓库代码为 Day 4 累计版本。

## 1. 今天在做什么

目标是把“向模型提问并拿到文本”封装成可复用的 Python 客户端。后面的聊天、工具调用和 Agent 循环都要调用这一层。

数据流是：

```text
main.py 接收输入
    → LLMClient.generate(prompt)
    → 校验输入
    → _request(prompt)
    → SDK 发送 HTTP 请求
    → 服务端运行模型并返回响应
    → 提取 output_text
    → main.py 展示回答
```

客户端负责通信、参数和响应处理；模型推理在服务端进行。本阶段不用自己训练模型，也不用 Agent 框架。

## 2. API、HTTP 与 SDK 的关系

**API** 是服务提供给程序使用的接口约定：请求发往哪里、传什么字段、如何认证、返回什么数据。

**HTTP** 是本项目访问远程模型服务所用的通信协议。请求包含地址、认证信息和模型输入，响应包含状态及生成结果。服务端返回的 HTTP 状态码可以帮助区分认证、参数、限流等问题。

**SDK** 是帮助我们调用 API 的库。`openai` Python SDK 负责构造请求、网络通信和响应对象转换，我们负责项目自己的核心逻辑。

```python
from openai import OpenAI

sdk = OpenAI(
    api_key="示意值，请勿在实际代码中硬编码",
    base_url="服务端提供的 API 地址",
    timeout=30.0,
    max_retries=0,
)
```

这里使用哪个 SDK，与最终调用哪个服务是两件事。设置第三方服务地址时，必须确认它兼容所调用的接口。**兼容 Chat Completions 不自动代表兼容 Responses。** 当前代码使用 `sdk.responses.create(...)`，真实服务兼容性仍需实测。

## 3. API Key、模型名、Base URL 各是什么

| 配置 | 含义 | 常见问题 |
| --- | --- | --- |
| `DEEPSEEK_API_KEY` | 服务端用于认证与关联账号用量的凭据 | 缺失、无效、账号不可用 |
| `LLM_MODEL` | 请求使用的模型标识 | 模型名不存在或账号无权限 |
| `LLM_BASE_URL` | API 服务地址 | 地址错误、接口路径不兼容、网络不通 |
| `timeout` | SDK 网络超时配置 | 连接或读取等待超时 |
| `max_retries` | SDK 自身重试次数 | 和业务重试叠加，导致请求次数超出预期 |

当前默认模型名和地址沿用学习代码；默认值存在不代表服务一定支持该模型及接口。

密钥放在本地 `.env`，仓库只提交 `.env.example`。环境变量可以把配置与代码分开，换账号、模型或服务时不必改业务逻辑。

```python
import os
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("DEEPSEEK_API_KEY")
model = os.getenv("LLM_MODEL", "deepseek-flash")
```

- `load_dotenv()` 读取找到的 `.env`，默认不覆盖已存在的环境变量。
- `os.getenv(name)` 读取变量，不存在时返回 `None`。
- `os.getenv(name, default)` 在变量不存在时使用默认值；变量存在但为空字符串时不会自动使用默认值。
- `model or settings.model` 使用第一个真值，因此空字符串也会回退。

Day 4 已将这些配置集中到 [config.py](../../../config.py)。

## 4. 为什么封装 LLMClient

如果每个功能都自行创建 SDK、拼装参数、解析响应和捕获异常，就会产生重复代码。封装后，上层只需：

```python
client = LLMClient()
answer = client.generate("你好")
```

对应的 Python 概念：

| 写法 | 在当前项目中的作用 |
| --- | --- |
| `class LLMClient` | 定义客户端类型 |
| `LLMClient()` | 创建一个客户端实例 |
| `__init__` | 初始化实例的配置及底层 SDK 对象 |
| `self.model` | 保存当前实例使用的模型名 |
| `self.client` | 保存底层 SDK 客户端，和外层 LLMClient 实例要区分 |
| `generate(self, prompt: str) -> str` | 接收文本并返回文本的方法 |
| `_request` | 内部共用请求方法；单下划线是使用约定，不是访问权限锁 |

类型注解帮助阅读、编辑器提示和静态检查，**不会单靠注解自动阻止错误类型**，因此仍要写运行时校验。

```python
if not isinstance(prompt, str):
    raise TypeError("prompt 必须是字符串")

if not prompt.strip():
    raise ValueError("prompt 不能为空")
```

先判断类型，再调用字符串方法。`strip()` 去掉首尾空白，所以全是空格的输入也会被拒绝。此处用它判断有效性，不代表自动修改原始 prompt。

## 5. 请求与响应怎样对应

当前请求的核心形式：

```python
response = self.client.responses.create(
    model=self.model,
    input=input_data,
)
```

`response` 是 SDK 响应对象，不是直接可打印的完整回答字符串。当前实现检查：

```python
if response.status != "completed":
    raise RuntimeError(f"模型响应未正常完成：{response.status}")

answer = response.output_text
if not answer:
    raise RuntimeError("模型未返回文本")
return answer
```

这样上层拿到的是 `str`，而不需要到处理解 SDK 的响应结构。检查完成状态能避免把截断或失败响应当成完整成功。

## 6. 异常处理：错误要能定位

| 异常 | 说明 |
| --- | --- |
| `AuthenticationError` | 认证失败，例如 Key 无效 |
| `PermissionDeniedError` | 账号或模型权限不足 |
| `RateLimitError` | 限流或相关额度问题，需结合实际响应判断 |
| `APITimeoutError` | 请求等待超时 |
| `APIConnectionError` | 无法正常连接服务 |
| `APIStatusError` | 服务端返回错误状态码 |
| `APIError` | SDK API 异常的更一般类别 |

`except` 从上往下匹配，应先写具体异常，再写一般异常。

```python
try:
    response = self.client.responses.create(...)
except AuthenticationError as e:
    raise RuntimeError("API Key 无效") from e
```

- `try` 中运行可能失败的操作。
- `except ... as e` 捕获指定类型的异常并命名。
- `raise` 向调用方报告失败。
- `from e` 保留原始异常链，方便调试时追查底层原因。

不要只返回空字符串或只打印一句“失败”后继续执行，否则上层无法可靠地区分成功与失败。

## 7. 追问：llm 下空的 __init__.py 有什么用

```text
llm/
├── __init__.py
└── client.py
```

在本项目中，`__init__.py` 明确标记 `llm` 是常规 Python 包，因此可以组织导入：

```python
from llm.client import LLMClient
```

其中 `llm` 是包，`client` 是模块文件，`LLMClient` 是模块内定义的类。

空文件表示目前不需要包级初始化逻辑。它与类的 `__init__()` 不是一回事：一个是文件，一个是实例初始化方法。Python 3.3+ 也支持不带该文件的命名空间包，但本项目保留它，使包结构更明确。

`if __name__ == "__main__": main()` 则用于让文件直接运行时启动程序，被其他模块导入时不自动进入聊天循环。

## 8. 对应代码与复习要点

- [llm/client.py](../../../llm/client.py)：客户端、输入校验、响应解析和异常转换。
- [config.py](../../../config.py)：当前累计版本的配置入口。
- [main.py](../../../main.py)：命令行入口。
- [.env.example](../../../.env.example)：配置模板。

运行方法见 [项目首页](../../../README.md)。能够解释“输入 → 校验 → SDK → 响应解析 → 返回文本”的流程，区分 SDK 与服务端，并能根据异常判断下一步排查方向，才算理解当天核心。Day 1 的单次调用不会自动保存多轮历史，这由 Day 2 解决。
