class UsageTracker:
    def __init__(self):
        self.reset()

    # 从 SDK 返回的对象或字典中读取字段
    # SDK 返回的 usage 可能是字典（{"input_tokens": 10}），也可能是对象（usage.input_tokens）
    @staticmethod
    def _get_value(data,key,default=0):
        if data is None:
            return default

        if isinstance(data,dict):
            value=data.get(key,default)
        else:
            value=getattr(data,key,default)

        return default if value is None else value

    # 记录一次请求的 Token 用量
    def record(self,usage):
        input_tokens=self._get_value(usage,"input_tokens")
        output_tokens=self._get_value(usage,"output_tokens")

        total_tokens=self._get_value(usage,"total_tokens",input_tokens+output_tokens)

        input_details = self._get_value(usage, "input_tokens_details", None)
        output_details = self._get_value(usage, "output_tokens_details", None)

        cached_tokens = self._get_value(input_details, "cached_tokens")
        reasoning_tokens = self._get_value(output_details, "reasoning_tokens")

        # 保存最近一次请求的用量
        self.last_request = {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "cached_tokens": cached_tokens,
            "reasoning_tokens": reasoning_tokens
        }

        # 累加总用量
        self.requests += 1
        self.input_tokens += input_tokens
        self.output_tokens += output_tokens
        self.total_tokens += total_tokens
        self.cached_tokens += cached_tokens
        self.reasoning_tokens += reasoning_tokens


    def summary(self):
        return {
            "requests":self.requests,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.total_tokens,
            "cached_tokens": self.cached_tokens,
            "reasoning_tokens": self.reasoning_tokens
        }


    def reset(self):
        self.requests = 0
        self.input_tokens = 0
        self.output_tokens = 0
        self.total_tokens = 0
        self.cached_tokens = 0
        self.reasoning_tokens = 0

        self.last_request = {}