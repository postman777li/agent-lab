from llm.client import LLMClient
from llm.stream import LLMStreamer
from collections.abc import Iterator
class ChatSession:
    def __init__(
        self,
        client:LLMClient,
        system_prompt:str|None=None
    ):
        self.client=client
        self.system_prompt=system_prompt

        # 初始化消息历史
        self.messages=[]

        if system_prompt:
            self.messages.append({
                "role":"system",
                "content":system_prompt
            })

    # 发送消息并获取回答
    def send(self,user_input:str)->str:

        if not isinstance(user_input, str):
            raise TypeError("用户输入必须是字符串")

        if not user_input.strip():
            raise ValueError("用户输入不能为空")

        # 1. 保存用户消息
        self.messages.append({
            "role":"user",
            "content":user_input
        })

        try:
            # 2. 将完整历史发送给模型
            answer=self.client.generate_messages(
                self.messages
            )

        except Exception:
            # 请求失败时，撤销本次用户消息
            self.messages.pop()
            raise

        # 3. 保存模型回答
        self.messages.append({
            "role":"assistant",
            "content": answer
        })

        # 4. 返回回答
        return answer

    #流式聊天
    def send_stream(self,user_input:str,streamer:LLMStreamer)->Iterator[str]:
        if not isinstance(user_input, str):
            raise TypeError("用户输入必须是字符串")

        if not user_input.strip():
            raise ValueError("用户输入不能为空")

        self.messages.append({
            "role":"user",
            "content":user_input
        })

        chunks=[]
        completed=False

        try:
            # 逐个获取模型生成的文本
            for chunk in streamer.stream(self.messages):
                chunks.append(chunk)
                yield chunk

            # 完整生成后，拼接所有文本
            answer="".join(chunks)

            if not answer:
                raise RuntimeError("模型未生成有效文本")

            self.messages.append({
                "role":"assistant",
                "content":answer
            })

            completed=True
            
        finally:
            # 如果中途失败或生成器被关闭，
            # 撤销本次未完成的用户消息
            if not completed:
                self.messages.pop()


    def reset(self):
        self.messages.clear()

        # 保留原来的 system prompt
        if self.system_prompt:
            self.messages.append({
                "role": "system",
                "content": self.system_prompt
            })

