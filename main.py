from llm.client import LLMClient
from llm.chat import ChatSession
from llm.stream import LLMStreamer
from llm.structured import (
    TaskExtractor,
    StructuredOutputError,
)

def main():
    try:
        #创建客户端
        client=LLMClient()

        # 2. 创建聊天会话
        chat=ChatSession(
            client=client,
            system_prompt="你是一个专业、友好的AI助手。"
        )
        # 创建流式输出器
        streamer=LLMStreamer(client=client,max_retries=2,base_delay=1.0)

        extractor = TaskExtractor(client)

        print("Agent Lab 已启动！")
        print("普通输入：多轮聊天")
        print("/extract：结构化任务提取")
        print("/reset：重置聊天")
        print("/exit：退出程序")

        while True:

            user_input=input("\n你：").strip()

            if user_input.lower() == "/exit":
                print("聊天结束。")
                break

            if user_input.lower() == "/reset":
                chat.reset()
                print("会话已重置！")
                continue

            if user_input == "/extract":

                text = input("请输入任务描述：")

                try:
                    task = extractor.extract(text)

                    print("\n结构化结果：")
                    print(
                        task.model_dump_json(indent=2)
                    )

                except (
                    ValueError,
                    TypeError,
                    RuntimeError,
                    StructuredOutputError
                ) as e:
                    print(f"提取失败：{e}")

                continue
            
            try:
                # 4. 发送消息
                print("\nAI：", end="", flush=True)
                # 流式获取回答
                for chunk in chat.send_stream(user_input,streamer):
                    print(chunk, end="", flush=True)

                print()

                # 显示最近一次请求的 Token 用量
                usage = streamer.usage.last_request

                if usage:
                    print(
                        f"\n[本次用量] "
                        f"输入：{usage['input_tokens']} "
                        f"| 输出：{usage['output_tokens']} "
                        f"| 总计：{usage['total_tokens']}"
                    )

                    total = streamer.usage.summary()

                    print(
                        f"[累计用量] "
                        f"请求：{total['requests']} 次 "
                        f"| Token：{total['total_tokens']}"
                    )
                

            except (ValueError, TypeError, RuntimeError) as e:
                print(f"请求失败：{e}")

    except (ValueError,TypeError,RuntimeError) as e:
        print(f"程序运行失败：{e}")

if __name__=="__main__":
    main()