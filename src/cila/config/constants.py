# constants.py

"""
共通設定ファイル
環境設定・ルールファイルのパス、および LLM プロンプトモジュール定義を集約
"""

import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, "config")
RULES_PATH = os.path.join(CONFIG_PATH, "rules")

# ==================================================
# YAML ファイルパス設定
# ==================================================

ENV_FILE = os.path.join(CONFIG_PATH, "env.yaml")
STATES_FILE = os.path.join(CONFIG_PATH, "states.yaml")
DEVICES_FILE = os.path.join(CONFIG_PATH, "devices.yaml")
ACTION_CATALOG_FILE = os.path.join(CONFIG_PATH, "action_catalog.yaml")
SETTINGS_FILE = os.path.join(CONFIG_PATH, "settings.yaml")
CONFLICT_TYPES_FILE = os.path.join(CONFIG_PATH, "conflict_types.yaml")

CRITICAL_RULES_FILE = os.path.join(RULES_PATH, "hard_rules.yaml")
FLEXIBLE_RULES_FILE = os.path.join(RULES_PATH, "soft_rules.yaml")


# ==================================================
# プロンプトモジュール定義（LLM呼び出し用キー）
# ==================================================

# --- 柔軟ルール検出プロンプト ---
# v7.1: 統一的なプロンプトモジュール (src/cila/constraints/soft/prompt.py)
# 実行コンテキストに応じて自動切り替え:
# - src/tests: src.cila.constraints.soft.prompt
# - evaluation: evaluation.prompts.soft.prompt_* (環境変数 CILA_USE_EVALUATION_PROMPTS で判定)
PROMPT_FLEX = {
    "COT": "src.cila.constraints.soft.prompt",
    "FEW": "src.cila.constraints.soft.prompt",
    "FEWCOT": "src.cila.constraints.soft.prompt",
    "COTSR": "src.cila.constraints.soft.prompt",
}

# --- 競合分類プロンプト ---
# v7.1: 統一的なプロンプトモジュール (src/cila/constraints/consistency/prompt.py)
# 実行コンテキストに応じて自動切り替え:
# - src/tests: src.cila.constraints.consistency.prompt
# - evaluation: evaluation.prompts.consistency.prompt_* (環境変数 CILA_USE_EVALUATION_PROMPTS で判定)
PROMPT_CON = {
    "COT": "src.cila.constraints.consistency.prompt",
    "FEW": "src.cila.constraints.consistency.prompt",
    "FEWCOT": "src.cila.constraints.consistency.prompt",
    "COTSR": "src.cila.constraints.consistency.prompt",
}


# ==================================================
# その他（必要に応じて）
# ==================================================
DEFAULT_PROMPT_FLEX_MODE = PROMPT_FLEX["COT"]  # 例: デフォルトモード設定
DEFAULT_PROMPT_CON_MODE = PROMPT_CON["COT"]  # 例: デフォルトモード設定