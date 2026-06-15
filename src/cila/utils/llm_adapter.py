"""
LLM Adapter

OpenAI APIを使ったLLM呼び出しの共通インターフェース
"""

import os
from typing import Optional

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
import time
from typing import List, Dict, Any, Union
from .llm_usage_tracker import add_usage

try:
    from openai import APIError, RateLimitError
except ImportError:
    APIError = Exception
    RateLimitError = Exception


# グローバルクライアント
_client = None


def _get_client():
    """OpenAIクライアントを取得"""
    global _client
    if _client is None:
        if not OPENAI_AVAILABLE:
            raise ImportError(
                "openai package is not installed. Install with: pip install openai"
            )
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError(
                "OPENAI_API_KEY environment variable is not set. "
                "Please set the OPENAI_API_KEY environment variable."
            )
        _client = OpenAI(api_key=api_key)
    return _client


def call_llm(
    prompt: Union[str, List[Dict[str, str]]],
    model: str = "gpt-4.1-nano",
    temperature: float = 0.3,
    max_tokens: int = 1000,
    max_retries: int = 2,
    retry_delay: float = 1.0,
    verbose: bool = False,
) -> str:
    """
    LLMを呼び出して応答を取得。
    リトライ機能とログ出力をサポート。

    Args:
        prompt: プロンプト（文字列またはメッセージリスト）
        model: モデル名
        temperature: 温度（創造性）
        max_tokens: 最大トークン数
        max_retries: 最大リトライ回数
        retry_delay: リトライ間隔（秒）
        verbose: ログ出力フラグ

    Returns:
        LLMの応答テキスト

    Raises:
        RuntimeError: LLM呼び出しが失敗した場合
    """
    client = _get_client()

    # メッセージリストの構築
    if isinstance(prompt, str):
        messages = [
            {
                "role": "system",
                "content": "You are a helpful IoT control assistant for IoT home automation. Please respond in JSON format when requested.",
            },
            {"role": "user", "content": prompt},
        ]
    else:
        messages = prompt

    # ログ出力
    if verbose:
        print(f"[LLM] Calling {model} with temperature={temperature}")
        print(f"[LLM] Prompt length: {sum(len(m.get('content', '')) for m in messages)} chars")

    # リトライ機能付き呼び出し
    for attempt in range(max_retries + 1):
        try:
            start_time = time.time()

            response = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )

            elapsed_time = time.time() - start_time

            result = response.choices[0].message.content.strip()
            usage_obj = getattr(response, "usage", None)
            prompt_tokens = int(getattr(usage_obj, "prompt_tokens", 0) or 0) if usage_obj is not None else 0
            completion_tokens = int(getattr(usage_obj, "completion_tokens", 0) or 0) if usage_obj is not None else 0
            total_tokens = int(getattr(usage_obj, "total_tokens", 0) or 0) if usage_obj is not None else 0
            add_usage(model=model, prompt_tokens=prompt_tokens, completion_tokens=completion_tokens, total_tokens=total_tokens)

            if verbose:
                print(f"[LLM] Success (attempt {attempt + 1}, {elapsed_time:.2f}s)")
                print(f"[LLM] Response length: {len(result)} chars")

            return result

        except RateLimitError as e:
            if attempt < max_retries:
                wait_time = retry_delay * (2 ** attempt)
                if verbose:
                    print(f"[LLM] Rate limit, retrying in {wait_time:.1f}s (attempt {attempt + 1}/{max_retries})")
                time.sleep(wait_time)
            else:
                raise RuntimeError(f"LLM call failed after {max_retries + 1} attempts: {str(e)}")

        except APIError as e:
            if attempt < max_retries:
                wait_time = retry_delay * (2 ** attempt)
                if verbose:
                    print(f"[LLM] API error, retrying in {wait_time:.1f}s (attempt {attempt + 1}/{max_retries})")
                time.sleep(wait_time)
            else:
                raise RuntimeError(f"LLM call failed after {max_retries + 1} attempts: {str(e)}")

        except Exception as e:
            if verbose:
                print(f"[LLM] Unexpected error: {type(e).__name__}: {str(e)}")
            raise RuntimeError(f"LLM call failed: {str(e)}")
