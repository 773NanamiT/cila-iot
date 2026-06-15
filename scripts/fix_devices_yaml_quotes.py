#!/usr/bin/env python3
"""
すべてのdevices.yamlファイルのon/offをクォートして修正するスクリプト。
YAMLがon/offをbooleanとして解釈する問題を修正します。
"""
import re
from pathlib import Path


def fix_yaml_file(file_path: Path) -> bool:
    """
    devices.yamlファイルのon/offをクォートする。
    
    Returns:
        True if modified, False otherwise
    """
    try:
        content = file_path.read_text(encoding='utf-8')
        original = content
        
        # "- on" を "- "on"" に置換（既にクォートされていない場合）
        content = re.sub(r'^(\s+)- on$', r'\1- "on"', content, flags=re.MULTILINE)
        
        # "- off" を "- "off"" に置換（既にクォートされていない場合）
        content = re.sub(r'^(\s+)- off$', r'\1- "off"', content, flags=re.MULTILINE)
        
        if content != original:
            file_path.write_text(content, encoding='utf-8')
            return True
        return False
        
    except Exception as e:
        print(f"Error processing {file_path}: {e}")
        return False


def main():
    """すべてのdevices.yamlファイルを修正"""
    project_root = Path(__file__).parent.parent
    
    # 対象ファイルを検索
    yaml_files = []
    
    # evaluation_scenarios内のdevices.yaml
    eval_dir = project_root / "evaluation" / "evaluation_scenarios"
    if eval_dir.exists():
        yaml_files.extend(eval_dir.rglob("devices.yaml"))
    
    # examples内のdevices.yaml（もしあれば）
    examples_dir = project_root / "examples"
    if examples_dir.exists():
        yaml_files.extend(examples_dir.rglob("devices.yaml"))
    
    print(f"見つかったdevices.yamlファイル: {len(yaml_files)}個")
    
    modified_count = 0
    for yaml_file in yaml_files:
        if fix_yaml_file(yaml_file):
            modified_count += 1
            print(f"✓ 修正: {yaml_file.relative_to(project_root)}")
    
    print(f"\n修正完了:")
    print(f"  対象ファイル: {len(yaml_files)}個")
    print(f"  修正済み: {modified_count}個")
    print(f"  変更なし: {len(yaml_files) - modified_count}個")


if __name__ == "__main__":
    main()
