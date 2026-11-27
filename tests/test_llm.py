
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from llm.client import LLMClient
from llm.structured import (
    TaskInfo,
    TaskExtractor,
    StructuredOutputError,
)
from llm.stream import LLMStreamer


# 创建不连接真实网络的客户端
@pytest.fixture
def fake_client():

    # 跳过真实 __init__，避免读取 Key
    client = object.__new__(LLMClient)

    client.model = "deepseek-flash"

    # 替换底层 SDK 客户端
    client.client = Mock()

    return client


# 1. 测试普通模型响应解析
#找到同名的 fixture 函数，执行该函数，将返回值传进去
def test_generate(fake_client):
    #Mock就是一个模拟对象 可以设定任何属性和函数
    fake_response = Mock()
    fake_response.status = "completed"
    fake_response.output_text = "你好！"

    fake_client.client.responses.create.return_value = (
        fake_response
    )

    result = fake_client.generate("你好")

    assert result == "你好！"

    fake_client.client.responses.create.assert_called_once()


# 2. 测试空输入被拒绝
def test_empty_prompt(fake_client):

    with pytest.raises(ValueError):
        fake_client.generate("")


# 3. 测试合法结构化数据
def test_task_valid():

    task = TaskInfo.model_validate_json(
        """
        {
            "title": "阅读Agent论文",
            "priority": "high",
            "due_date": "2026-12-05"
        }
        """
    )

    assert task.priority == "high"
    assert task.due_date.year == 2026


# 4. 测试非法优先级
def test_task_invalid():

    with pytest.raises(ValidationError):

        TaskInfo(
            title="阅读Agent论文",
            priority="urgent"
        )


# 5. 测试模型输出结构错误
def test_extractor_invalid_response(fake_client):

    fake_client.generate_json = Mock(
        return_value='{"title":"论文","priority":"urgent"}'
    )

    extractor = TaskExtractor(fake_client)

    with pytest.raises(StructuredOutputError):
        extractor.extract("整理论文")

    fake_client.generate_json.assert_called_once()


# 6. 测试流式输出与 Token 统计
def test_stream_usage(fake_client):

    chunk = Mock()
    chunk.type = "response.output_text.delta"
    chunk.delta = "你好"

    completed = Mock()
    completed.type = "response.completed"
    completed.response.usage = {
        "input_tokens": 5,
        "output_tokens": 3,
        "total_tokens": 8
    }

    fake_client.create_stream = Mock(
        return_value=iter([chunk, completed])
    )

    streamer = LLMStreamer(fake_client)

    result = list(streamer.stream("你好"))

    assert result == ["你好"]
    assert streamer.usage.summary()["total_tokens"] == 8
