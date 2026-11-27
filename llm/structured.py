import json
from datetime import date
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError
)

from llm.client import LLMClient

#定义任务的数据结构
class TaskInfo(BaseModel):

    model_config=ConfigDict(extra="forbid")

    title:str=Field(min_length=1,description="任务的简短标题")
    priority:Literal["low","medium","high"]=Field(description="任务优先级")
    due_date:date|None=Field(default=None,description="截止日期，格式 YYYY-MM-DD")

# 自定义结构化输出异常
class StructuredOutputError(Exception):
    pass

# 自然语言任务提取器
class TaskExtractor:
    def __init__(self,client:LLMClient):
        self.client=client

    def extract(self,user_input:str)->TaskInfo:

        if not isinstance(user_input,str):
            raise TypeError("输入必须是字符串")

        if not user_input.strip():
            raise ValueError("输入不能为空")

        # 从 Pydantic 模型获取 JSON Schema
        schema=TaskInfo.model_json_schema()

        # 将 Schema 转成 JSON 文本
        schema_text=json.dumps(
            schema,
            ensure_ascii=False
        )

        # 构建 Messages
        messages = [
            {
                "role": "system",
                "content": (
                    "你是一个任务信息提取器。"
                    "请根据用户输入提取任务信息。"
                    "只输出JSON对象，不要解释，也不要Markdown代码块。"
                    "任务优先级只能是 low、medium、high。"
                    "没有明确截止日期时，due_date必须为null。"
                    "不能编造日期。"
                    "JSON必须遵守以下结构：\n"
                    + schema_text
                )
            },
            {
                "role": "user",
                "content": user_input
            }
        ]

        # 请求模型生成 JSON
        result = self.client.generate_json(messages)

        try:
            # 解析并校验 JSON
            task = TaskInfo.model_validate_json(result)

        except ValidationError as e:
            raise StructuredOutputError(
                f"模型输出不符合任务结构：{e}"
            ) from e

        return task
