# yaml_loader.py
from pathlib import Path
import yaml

def load_yaml_file(filename: str):
    """
    ファイル名だけで、優先ディレクトリ順にYAMLファイルを探して読み込む。
    
    優先順位:
    - config/
    - rules/
    - プロジェクトルート直下

    Parameters:
        filename (str): 例: "devices.yaml", "env.yaml"

    Returns:
        dict: YAMLの内容

    Raises:
        FileNotFoundError: 該当ファイルが見つからない場合
    """
    project_root = Path(__file__).resolve().parent.parent
    search_dirs = ["config", "rules", "."]

    # If the caller passed a path (absolute or relative) that exists on disk,
    # load it directly. This allows callers to pass scenario-local files like
    # "evaluation_scenarios/.../devices.yaml".
    direct_path = Path(filename)
    if direct_path.exists():
        with open(direct_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)

    for dir_name in search_dirs:
        candidate_path = project_root / dir_name / filename if dir_name != "." else project_root / filename
        if candidate_path.exists():
            with open(candidate_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)

    # 見つからなかった場合はエラー
    raise FileNotFoundError(
        f"'{filename}' が次のいずれにも見つかりません: {', '.join(search_dirs)}"
    )
