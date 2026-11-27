
import os

from dotenv import load_dotenv


class Settings:

    def __init__(self):
        load_dotenv()

        self.api_key = os.getenv("DEEPSEEK_API_KEY")

        self.model = os.getenv(
            "LLM_MODEL",
            "deepseek-flash"
        )

        self.base_url = os.getenv(
            "LLM_BASE_URL",
            "https://api.deepseek.com"
        )

        self.timeout = 30.0
        self.max_retries = 0
