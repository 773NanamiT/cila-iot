# file_utils.py

from .yaml_loader import load_yaml_file

def load_catalogs(action_catalog_path: str, devices_path: str):
    """
    引数で指定されたパスから YAML を読み込む。
    ハードコードしないことで utils を汎用化している。
    """
    action_catalog = load_yaml_file(action_catalog_path)
    devices = load_yaml_file(devices_path)
    return action_catalog, devices
