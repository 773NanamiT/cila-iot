import os
import yaml

def load_yaml_file_test(path: str):
    """
    絶対パスまたは相対パスで指定された YAML ファイルをそのまま読み込む。
    テスト／評価専用の YAML ローダー。
    """
    if not os.path.exists(path):
        raise FileNotFoundError(f"YAMLファイルが見つかりません: {path}")

    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)
