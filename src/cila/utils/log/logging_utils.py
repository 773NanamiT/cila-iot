# logging_utils.py
import json
from pathlib import Path
import datetime

def write_log(entry: dict, log_dir: str = "logs"):
    """
    ログエントリを日付ごとのJSONLファイルに保存する。
    """
    date_str = datetime.datetime.now().strftime('%Y%m%d')
    log_path = Path(log_dir) / f"log_{date_str}.jsonl"
    log_path.parent.mkdir(exist_ok=True)

    with open(log_path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
