# llm_client.py

import os
from openai import OpenAI
from dotenv import load_dotenv
from ...utils.common.debug import debug_print

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def call_combined_llm(messages):
    """
    複数提案統合（combined resolution）専用の LLM 呼び出し。
    """
    debug_print("[LLM] Combined resolution 実行")

    response = client.chat.completions.create(
        model="gpt-4.1-nano",
        messages=messages,
        temperature=0.5
    )

    return response.choices[0].message.content.strip()
