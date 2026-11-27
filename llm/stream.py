import random
import time

from collections.abc import Iterator

from openai import (
    APIConnectionError,
    APITimeoutError,
    InternalServerError,
    RateLimitError,
)

from llm.client import LLMClient
from llm.usage import UsageTracker

class StreamInterruptedError(Exception):
    pass

RETRYABLE_ERRORS = (
    APIConnectionError,   # 连接失败
    APITimeoutError,      # 超时
    RateLimitError,       # 被限流（请求太多）
    InternalServerError,  # 服务器 500
)

class LLMStreamer:
    def __init__(self,client:LLMClient,max_retries:int=2,base_delay:float=1.0):
        if max_retries<0:
            raise ValueError("max_retries 不能小于 0")

        self.client=client
        self.max_retries=max_retries
        self.base_delay=base_delay

        # 创建 Token 统计器
        self.usage=UsageTracker()

    # 流式生成
    def stream(self,input_data:str|list[dict[str,str]])->Iterator[str]:
        if isinstance(input_data, str):
            if not input_data.strip():
                raise ValueError("输入不能为空")

        elif isinstance(input_data, list):
            if not input_data:
                raise ValueError("messages 不能为空")

        else:
            raise TypeError("输入必须是字符串或消息列表")

        for attempt in range(self.max_retries+1):
            has_output=False

            try:
                events=self.client.create_stream(input_data)

                terminal_received=False
                # 每个 event 都是一个带类型的对象，里面至少有一个 type 属性
                for event in events:
                    if event.type=="response.output_text.delta":
                        if event.delta:
                            has_output=True

                            # 返回当前文本片段
                            yield event.delta
                    # 处理最终事件
                    elif event.type in{
                        "response.completed",
                        "response.incomplete",
                        "response.failed"
                    }:
                        terminal_received=True

                        response=event.response
                        # 获取最终 Token 用量
                        usage=getattr(response,"usage",None)

                        if usage is not None:
                            self.usage.record(usage)

                        if event.type=="response.completed":
                            return

                        if event.type == "response.incomplete":
                            raise RuntimeError(
                                "模型回答未完整生成，可能达到输出 Token 上限"
                            )

                        error = getattr(
                            response, "error", None
                        )

                        raise RuntimeError(
                            f"模型生成失败：{error}"
                        )
                # 没有收到最终事件，说明连接可能中断
                if not terminal_received:
                    raise StreamInterruptedError(
                        "流式连接结束，但未收到最终事件"
                    )

            except RETRYABLE_ERRORS+(StreamInterruptedError,) as e:
                # 已经输出内容，不再重试，避免重复输出
                if has_output:
                    raise RuntimeError(
                        "流式输出中途发生异常，已停止自动重试"
                    ) from e

                # 达到最大重试次数
                if attempt >= self.max_retries:
                    raise RuntimeError(
                        f"请求失败，已达到最大重试次数：{self.max_retries}"
                    ) from e

                # 指数退避 + 随机延迟
                delay = (
                    self.base_delay * (2 ** attempt)
                    + random.uniform(0, 0.3)
                )

                time.sleep(delay)