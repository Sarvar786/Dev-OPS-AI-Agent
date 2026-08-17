import os

os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"

from litellm import completion

from client.config import (
    GROQ_API_KEY,
    MODEL,
)


class LLM:

    def __init__(self):

        self.model = MODEL

        self.api_key = GROQ_API_KEY

    def chat(self, messages: list[dict], tools: list[dict] | None = None):
        kwargs = {
            "model": self.model,
            "api_key": self.api_key,
            "messages": messages,
            "drop_params": True,
        }

        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        response = completion(**kwargs)

        return response.choices[0].message
