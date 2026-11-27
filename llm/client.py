from openai import (
    OpenAI,
    AuthenticationError,
    PermissionDeniedError,
    RateLimitError,
    APITimeoutError,
    APIConnectionError,
    APIStatusError,
    APIError,
)

from config import Settings

class LLMClient:
    def __init__(
        self,
        model:str|None=None,
        api_key:None=None,
    ):
        
        settings=Settings()

        self.model = model or settings.model
        self.api_key = api_key or settings.api_key
        self.base_url = settings.base_url
        
        # 创建底层 SDK 客户端
        self.client=OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            timeout=settings.timeout,
            max_retries=settings.max_retries
        )

    def generate(self,prompt:str)->str:
        # 校验用户输入
        if not isinstance(prompt,str):
            raise TypeError("prompt必须是字符串")

        if not prompt.strip():
            raise ValueError("prompt不能为空")

        return self._request(prompt)

    # 多轮对话请求
    def generate_messages(
        self,
        messages:list[dict[str,str]]
    )->str:
        if not isinstance(messages,list):
            raise TypeError("messages 必须是列表")

        if not messages:
            raise ValueError("messages 不能为空")

        for message in messages:
            if not isinstance(message,dict):
                raise TypeError("每条消息必须是字典")

            if message.get("role") not in{
                "system","user","assistant"
            }:
                raise ValueError("不支持的消息角色")

            if not isinstance(message.get("content"), str):
                raise TypeError("消息 content 必须是字符串")

        return self._request(messages)

    # 结构化 JSON 生成
    def generate_json(self,messages:list[dict[str,str]])->str:
        if not isinstance(messages, list) or not messages:
            raise ValueError("messages 必须是非空列表")

        return self._request(
            messages,
            json_mode=True
        )

    def create_stream(
        self,
        input_data: str | list[dict[str, str]]
    ):
        return self.client.responses.create(
            model=self.model,
            input=input_data,
            stream=True
        )
    
    # 底层统一请求方法
    def _request(
        self,
        input_data: str | list[dict[str,str]],
        json_mode: bool = False
    )->str:
        try:
            params={
                "model":self.model,
                "input":input_data
            }
            if json_mode:
                params["text"]={
                    "format": {
                        "type": "json_object"
                    }
                }
                params["max_output_tokens"] = 1024

            # 发送请求
            response=self.client.responses.create(
                **params
            )

            if response.status != "completed":
                raise RuntimeError(
                    f"模型响应未正常完成：{response.status}"
                )

            # 提取生成文本
            answer=response.output_text

            if not answer:
                raise RuntimeError(
                    "模未返回文本，需检查相应内容"
                )

            return answer

        except AuthenticationError as e:
            raise RuntimeError(
                "API KEY无效"
            ) from e

        except PermissionDeniedError as e:
            raise RuntimeError(
                "没有权限调用该模型或服务"
            ) from e

        except RateLimitError as e:
            raise RuntimeError(
                "请求受到限制，请检查额度和速率限制"
            ) from e

        except APITimeoutError as e:
            raise RuntimeError(
                "模型请求超时"
            ) from e

        except APIConnectionError as e:
            raise RuntimeError(
                "无法连接模型服务器，请检查网络"
            ) from e

        except APIStatusError as e:
            raise RuntimeError(
                f"API 返回错误状态码：{e.status_code}"
            ) from e

        except APIError as e:
            raise RuntimeError(
                f"模型 API 调用失败：{e}"
            ) from e