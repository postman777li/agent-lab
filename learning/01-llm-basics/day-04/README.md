# Day 4：结构化输出、配置与 Mock 测试

[上一天](../day-03/README.md) · [返回模块目录](../README.md)

状态：已完成（用户确认）。根据模块一窗口 Day 4 讲解及后续“test_llm、Mock 和陌生语法”追问整理。代码完成不等于已独立掌握全部测试技巧，下面保留逐步解释供复习。

## 1. 为什么不能只有自然语言回答

“请整理 Agent 论文，优先级高，2026 年 12 月 5 日前完成”是自然语言。人能读懂，但程序需要确定的字段，才能存数据库、传工具参数或安排任务。

目标数据：

```json
{
  "title": "整理 Agent 论文",
  "priority": "high",
  "due_date": "2026-12-05"
}
```

完整流程：

```text
用户自然语言
    → TaskExtractor 构建规则和 Schema 提示
    → LLMClient.generate_json()
    → JSON 字符串
    → Pydantic 解析与校验
    → TaskInfo 对象
    → main.py 展示或后续业务处理
```

## 2. JSON、Python Dict 与 JSON Schema

JSON 是文本数据格式；Python Dict 是内存中的对象。看起来接近，但不能混为一谈：

| 内容 | JSON | Python |
| --- | --- | --- |
| 空值 | null | None |
| 布尔 | true / false | True / False |
| 对象键 | 双引号字符串 | 可用多种可哈希类型 |
| 本项目传递方式 | 字符串 | 字典、列表、模型对象 |

```python
import json

text = '{"title": "阅读论文", "due_date": null}'
data = json.loads(text)                   # JSON 字符串 → Python 对象
text_again = json.dumps(data, ensure_ascii=False)  # Python 对象 → JSON 字符串
```

`loads` 读取字符串，`dumps` 生成字符串。`ensure_ascii=False` 让中文直接保留，便于阅读，并不是开启中文理解能力。

合法 JSON 也可能有错误业务数据，例如 `{"title": 123, "priority": "urgent"}`。**JSON Schema** 描述字段结构、类型、必填项和允许值：

```json
{
  "type": "object",
  "properties": {
    "title": {"type": "string", "minLength": 1},
    "priority": {"type": "string", "enum": ["low", "medium", "high"]}
  },
  "required": ["title", "priority"],
  "additionalProperties": false
}
```

这只是帮助理解的简化例子；当前完整规则由 `TaskInfo.model_json_schema()` 生成，包含可空日期等定义。

## 3. Pydantic 把规则变成 Python 数据模型

当前模型定义的核心：

```python
class TaskInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, description="任务的简短标题")
    priority: Literal["low", "medium", "high"]
    due_date: date | None = Field(default=None)
```

| 写法 | 含义 |
| --- | --- |
| `BaseModel` | 提供数据解析、校验和导出能力的基类 |
| `Field(min_length=1)` | 标题至少一个字符；不等于自动排除纯空格 |
| `description` | 字段解释，可进入 Schema 帮助模型理解 |
| `Literal[...]` | 只接受列出的优先级值 |
| `date \| None` | 日期对象或空值 |
| `default=None` | 字段省略时默认空值 |
| `extra="forbid"` | 拒绝未定义字段 |

这里使用 Pydantic v2。普通 Python 类型注解不会自动校验，Pydantic 则会根据模型规则执行校验和允许的转换；默认不代表所有字段都是严格类型模式。

```python
task = TaskInfo.model_validate_json(
    '{"title":"阅读论文","priority":"high","due_date":"2026-12-05"}'
)
print(task.title)
print(task.due_date.year)  # 日期文本已被解析为 datetime.date
```

常用方法：

| 方法 | 用途 |
| --- | --- |
| `model_json_schema()` | 生成 Schema 字典 |
| `model_validate_json(text)` | 解析 JSON 字符串并校验，返回模型对象 |
| `model_dump()` | 导出 Python 字典；默认可能保留 date 等 Python 类型 |
| `model_dump_json(indent=2)` | 导出可显示的 JSON 文本 |

非法优先级、无效日期、缺少必填字段、额外字段等会触发 `ValidationError`。结构正确不代表语义正确：标题可能理解错、日期可能被编造，这还需要后续语义检查和评测。

首次仓库整理已把手敲代码中的 `titile` 修正为 `title`，与教程、JSON 示例及测试一致。

## 4. JSON 模式与 Schema 校验为什么都要有

当前 Responses 风格请求使用：

```python
params["text"] = {"format": {"type": "json_object"}}
params["max_output_tokens"] = 1024
```

JSON 模式面向可解析的 JSON 输出，不能单靠它保证所有业务字段满足规则。当前代码把 Schema 放入 system prompt，再在本地校验，没有使用服务端严格 Schema 约束来替代本地检查。

`max_output_tokens` 限制输出预算；如果响应未完整生成，JSON 可能不完整，因此客户端也检查 `response.status`。参数和模式支持需要以实际使用的服务为准；Responses 的 `text.format` 与 Chat Completions 的 `response_format` 不能混用。

本项目的职责分工：

1. Prompt 告诉模型需要哪些字段，优先级范围是什么，无明确日期时用 null，不能编造日期。
2. JSON 模式约束输出形式。
3. Pydantic 校验程序能够检查的结构规则。
4. 业务层和后续 Evaluation 检查语义是否符合输入。

## 5. TaskExtractor.extract() 如何执行

```python
schema = TaskInfo.model_json_schema()
schema_text = json.dumps(schema, ensure_ascii=False)
# 把 schema_text 和提取要求放入 system 消息
result = self.client.generate_json(messages)

try:
    task = TaskInfo.model_validate_json(result)
except ValidationError as e:
    raise StructuredOutputError("模型输出不符合任务结构") from e
return task
```

先检查用户输入，再生成规则、请求模型、解析校验，最后返回 `TaskInfo`。调用方拿到的是对象，不必再次自行解析自由文本。

`StructuredOutputError` 是本项目自定义异常，帮助上层识别“模型输出结构不合格”。`from e` 保留详细校验原因。网络调用在校验的 try 块之前，网络异常不会被伪装成结构错误。当前也没有自动修复非法 JSON 的循环。

## 6. 配置管理与 **params

Day 4 将配置集中到 [config.py](../../../config.py) 的 `Settings` 中。客户端读取一次配置并初始化 SDK，避免每个组件重复处理环境变量。改变已经创建的客户端所用配置，通常需要重新创建客户端。

```python
params = {"model": self.model, "input": messages}
response = self.client.responses.create(**params)
```

这里 `**params` 将字典展开为关键字参数，等价于：

```python
response = self.client.responses.create(
    model=self.model,
    input=messages,
)
```

这样普通模式与 JSON 模式可共用请求逻辑，只按需增加参数。`*args` 常用于位置参数，当前这个调用用的是关键字参数展开 `**`。

[pyproject.toml](../../../pyproject.toml) 描述依赖、Python 版本、构建设置和 pytest 配置；开发依赖里包含 pytest。`.env` 保存真实本地配置，`.env.example` 提供模板。

## 7. 追问：测试代码到底在验证什么

单元测试自动检查某个具体行为是否满足预期。它不是把主程序再跑一遍，也不是所有测试都要连真实模型。

```python
def add(a, b):
    return a + b

def test_add():
    assert add(1, 2) == 3
```

`assert` 的条件为 True 时继续执行，为 False 时抛出 `AssertionError`。pytest 查找并运行约定命名的测试，报告通过与失败。断言适合测试预期，业务输入校验继续使用显式 if 和 raise。

本项目的基本模式是 **AAA**：

| 阶段 | 做什么 | 当前示例 |
| --- | --- | --- |
| Arrange | 准备输入与依赖 | 设置假响应 |
| Act | 执行被测逻辑 | 调用真正的 generate |
| Assert | 检查结果 | 判断输出和调用次数 |

## 8. Mock：替换外部依赖，保留被测代码

`Mock` 来自 Python 标准库 `unittest.mock`，不用额外安装。它可以模拟对象属性、函数返回值，并记录调用：

```python
from unittest.mock import Mock

func = Mock(return_value=100)
result = func("hello")
assert result == 100
func.assert_called_once()
```

`return_value` 表示调用 Mock 时返回什么，下面两种设置等价：

```python
func = Mock(return_value=100)
# 或：
func = Mock()
func.return_value = 100
```

Mock 可自动创建子属性，因此可以设置 `sdk.responses.create.return_value`。`call_count` 记录调用次数；`assert_called_once()` 只检查恰好调用一次，**不检查参数是否正确**，检查参数可使用 `assert_called_once_with(...)`。

为什么需要它？响应解析测试只想验证自己的 Python 逻辑，不应每次依赖网络、真实 Key、服务可用性和 Token 费用。

## 9. fixture：fake_client 参数是谁传的

```python
@pytest.fixture
def numbers():
    return [1, 2, 3]

def test_sum(numbers):
    assert sum(numbers) == 6
```

`@pytest.fixture` 把函数注册为测试准备机制。pytest 发现测试参数名为 `numbers`，找到同名 fixture，执行它并传入返回值。这是 pytest 提供的注入规则，不是普通 Python 调用函数时会自动发生的行为。

当前 `fake_client` 也是这样传入各测试的。默认 function 作用域下，每个使用它的测试都会获得单独准备的实例，减少测试间状态污染。

## 10. object.__new__：创建对象但跳过初始化

当前 fixture：

```python
@pytest.fixture
def fake_client():
    client = object.__new__(LLMClient)
    client.model = "deepseek-flash"
    client.client = Mock()
    return client
```

正常的 `LLMClient()` 包含创建对象和执行 `__init__()` 初始化。这里直接创建实例，跳过读取配置、检查凭据及构建真实 SDK 的初始化逻辑，再手动补上被测方法需要的属性。

| 名称 | 真正是什么 |
| --- | --- |
| `fake_client` | 真实 LLMClient 实例，跳过正常初始化 |
| `fake_client.generate` | 真实业务方法 |
| `fake_client._request` | 真实业务方法 |
| `fake_client.client` | Mock，替代底层 SDK |
| `fake_response` | Mock，替代 API 响应 |

这是当前教学测试的局部技巧，不是日常创建业务对象的推荐方式。未手动补齐的实例属性可能不存在，后续代码变化时 fixture 也要相应维护；依赖注入或 patch 是其他可选方式。

## 11. test_llm.py 的六个测试逐项解释

### 11.1 test_generate：真方法如何接到假响应

```python
fake_response = Mock()
fake_response.status = "completed"
fake_response.output_text = "你好！"
fake_client.client.responses.create.return_value = fake_response

result = fake_client.generate("你好")
assert result == "你好！"
fake_client.client.responses.create.assert_called_once()
```

执行路径：

```text
真实 generate("你好")
    → 真实输入校验
    → 真实 _request()
    → SDK 方法位置被 Mock 接管，返回 fake_response
    → 真实状态检查、output_text 提取
    → assert 验证返回值
```

只替换了外部调用，没有把想验证的 generate 自己换掉。如果连被测方法也替换，测试就无法说明它的内部逻辑是否正确。

### 11.2 test_empty_prompt：预期异常也是正确行为

```python
with pytest.raises(ValueError):
    fake_client.generate("")
```

`with` 使用上下文管理器；`pytest.raises(ValueError)` 检查代码块是否抛出该异常或其子类。抛出符合预期则通过，不抛出或抛出不匹配异常则失败。

这证明空字符串应被拒绝，而不是“测试报错了所以失败”。现有测试没有断言 SDK 调用次数，因此只直接验证了异常类型。

### 11.3 test_task_valid：合法 JSON 与日期转换

把合法 JSON 传入 `TaskInfo.model_validate_json()`，检查优先级，以及 `task.due_date.year == 2026`。后者也验证了日期不是未解析的普通字符串。它完全在本地执行，不需要 Mock。

### 11.4 test_task_invalid：拒绝不支持的枚举值

使用 `priority="urgent"` 构造 TaskInfo，并预期 `ValidationError`。当前 title 等其他字段合法，因此它针对的是优先级约束。

### 11.5 test_extractor_invalid_response：这次替换更上一层

```python
fake_client.generate_json = Mock(
    return_value='{"title":"论文","priority":"urgent"}'
)
extractor = TaskExtractor(fake_client)
with pytest.raises(StructuredOutputError):
    extractor.extract("整理论文")
```

这次要测的是 TaskExtractor，所以直接替换它依赖的 `generate_json()`。真实 extract 收到非法数据，真实 Pydantic 抛出 ValidationError，再由真实业务代码转换成 StructuredOutputError。

测试 1 测客户端，模拟 SDK；测试 5 测提取器，模拟客户端。**想验证哪一层，就隔离它所依赖的外部层。**

### 11.6 test_stream_usage：用两个事件模拟流

准备一个 delta 事件和一个 completed 事件；前者携带“你好”，后者携带输入 5、输出 3、总计 8 的 usage。模拟流返回：

```python
fake_client.create_stream = Mock(
    return_value=iter([chunk, completed])
)
result = list(streamer.stream("你好"))
assert result == ["你好"]
assert streamer.usage.summary()["total_tokens"] == 8
```

`iter([chunk, completed])` 创建按顺序产出两个事件的迭代器。`list(streamer.stream(...))` 消费整个真实生成器，触发文本提取和用量记录，最后收集产出的文本片段。

同一个迭代器耗尽后不能重放；当前测试只有一次正常尝试，这样设置足够。若测试重试，需要为每次调用提供合适的新流。

## 12. 怎么运行、通过后能证明什么

从仓库根目录运行：

```powershell
python -m pytest tests/test_llm.py -v
```

应发现六项测试。安装和虚拟环境命令见 [项目首页](../../../README.md)。

这些测试检查本地确定性逻辑：响应提取、空输入、合法与非法结构、异常转换、流式用量。**六项通过不能证明真实服务支持 Responses API、JSON 模式或当前模型，也不能证明真实提取语义一定正确。** 真实连通性和效果需要单独运行检查。

CLI 中输入 `/extract` 后再输入任务描述，程序输出格式化 JSON；普通输入仍使用流式多轮聊天，`/reset` 和 `/exit` 继续可用。

## 13. 文件与后续衔接

- [llm/structured.py](../../../llm/structured.py)：TaskInfo、TaskExtractor 与结构异常。
- [llm/client.py](../../../llm/client.py)：JSON 请求模式、统一响应处理。
- [tests/test_llm.py](../../../tests/test_llm.py)：上述六项测试。
- [config.py](../../../config.py)：统一模型配置。
- [pyproject.toml](../../../pyproject.toml)：依赖、打包与 pytest 设置。
- [main.py](../../../main.py)：聊天与提取的命令行入口。

模块一产出统一模型调用层、会话管理、流式处理、Token 统计和结构校验。模块二 Tool Calling 会在此基础上增加工具 Schema、注册、校验和执行。此次笔记整理沿用现有实现；尚未验证的真实 API 兼容性及未覆盖的重试、会话恢复路径继续保留为后续检查项。
