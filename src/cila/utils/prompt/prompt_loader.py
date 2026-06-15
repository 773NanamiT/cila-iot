# prompt_loader.py
import importlib
from pathlib import Path


def _is_evaluation_context() -> bool:
    """
    現在の実行コンテキストが評価実験環境かどうかを判定。
    - 呼び出しスタックから evaluation/ フォルダ内か判定
    - または環境変数 CILA_USE_EVALUATION_PROMPTS を確認
    """
    import inspect
    import os
    
    # 環境変数をまず確認
    if os.getenv("CILA_USE_EVALUATION_PROMPTS") == "1":
        return True
    
    # コールスタックから evaluation/ フォルダ内での実行か確認
    for frame_info in inspect.stack():
        frame_file = frame_info.filename
        if "evaluation" in frame_file and ("experiments" in frame_file or "core" in frame_file):
            return True
    
    return False


def _map_prompt_module(prompt_module_name: str) -> str:
    """
    プロンプトモジュール名を、実行コンテキストに応じて変換。
    
    src/tests コンテキスト:
    - src.cila.constraints.soft.prompt → そのまま
    - src.cila.constraints.consistency.prompt → そのまま
    
    evaluation コンテキスト:
    - src.cila.constraints.soft.prompt → evaluation.prompts.soft.prompt_cot (or other method)
    - src.cila.constraints.consistency.prompt → evaluation.prompts.consistency.prompt_cot (or other method)
    """
    if prompt_module_name is None:
        return None
    
    if not _is_evaluation_context():
        # src/tests コンテキスト: そのまま返す
        return prompt_module_name
    
    # evaluation コンテキスト: backends.py で指定されたモジュール名をそのまま使う
    # - evaluation.prompts... → LLMバックエンド用プロンプト
    # - src.cila.constraints... → SRCバックエンド用プロンプト
    
    return prompt_module_name


def _load_prompt_function(prompt_module_name: str):
    """
    指定モジュールを動的に読み込み、その中の make_prompt 関数を取得。
    実行コンテキストに応じてプロンプトパスを自動切り替え。
    """
    # プロンプトモジュール名を実行コンテキストに応じて変換
    mapped_module = _map_prompt_module(prompt_module_name)
    
    module = importlib.import_module(mapped_module)
    if not hasattr(module, "make_prompt"):
        raise AttributeError(f"モジュール {mapped_module} に make_prompt が存在しません。")
    return getattr(module, "make_prompt")
