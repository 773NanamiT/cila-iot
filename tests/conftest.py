"""
pytest configuration and fixtures for CILA-IoT tests
"""

import sys
from pathlib import Path
import yaml
import pytest

# プロジェクトルートをパスに追加
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture
def scenario_path():
    """tests/scenario フォルダのパス"""
    return Path(__file__).parent / "scenario"


@pytest.fixture
def load_yaml_file(scenario_path):
    """YAMLファイルを読み込むヘルパー関数"""
    # 'on', 'off', 'yes', 'no' をブール値に変換しないようにする
    class NoAliasLoader(yaml.SafeLoader):
        pass
    
    # ブール値コンストラクタを削除
    for ch in "yYnNoO":
        if ch in NoAliasLoader.yaml_implicit_resolvers:
            NoAliasLoader.yaml_implicit_resolvers[ch] = [
                (tag, regexp) for tag, regexp in NoAliasLoader.yaml_implicit_resolvers[ch]
                if tag != 'tag:yaml.org,2002:bool'
            ]
    
    def _load(filename):
        filepath = scenario_path / filename
        with open(filepath, encoding="utf-8") as f:
            return yaml.load(f, Loader=NoAliasLoader)
    return _load


@pytest.fixture
def devices(load_yaml_file):
    """デバイスカタログを読み込む"""
    return load_yaml_file("devices.yaml")


@pytest.fixture
def env(load_yaml_file):
    """環境設定を読み込む"""
    return load_yaml_file("env.yaml")


@pytest.fixture
def states(load_yaml_file):
    """デバイス状態を読み込む"""
    return load_yaml_file("states.yaml")


@pytest.fixture
def critical_rules(load_yaml_file):
    """ハード制約ルールを読み込む"""
    return load_yaml_file("critical_rules.yaml")


@pytest.fixture
def flexible_rules(load_yaml_file):
    """ソフト制約ルールを読み込む"""
    return load_yaml_file("flexible_rules.yaml")


@pytest.fixture
def consistency_rules(load_yaml_file):
    """整合性制約ルールを読み込む"""
    return load_yaml_file("consistency_rules.yaml")


@pytest.fixture
def scenario(load_yaml_file):
    """テストシナリオを読み込む"""
    return load_yaml_file("scenario.yaml")


@pytest.fixture
def user_request(load_yaml_file):
    """ユーザ要求を読み込む"""
    return load_yaml_file("user_request.yaml")


@pytest.fixture
def gold_labels(load_yaml_file):
    """ゴールドラベルを読み込む"""
    return load_yaml_file("gold.yaml")


@pytest.fixture
def pipeline(critical_rules, flexible_rules, devices):
    """CILAPipelineインスタンスを作成"""
    from src.cila.agent.orchestration.pipeline import CILAPipeline
    from src.cila.utils.normalization.device_normalizer import DeviceNormalizer
    
    pipeline = CILAPipeline()
    
    # DeviceNormalizerにデバイス定義を明示的に設定
    # これにより、evaluate_rule でデバイスが正しく認識される
    device_normalizer = DeviceNormalizer(device_definitions=devices)
    
    # テストルールをエージェントに設定
    if critical_rules:
        pipeline.constraint_reasoning_agent.hard_agent.set_hard_rules(critical_rules)
        print(f"[Fixture] Loaded {len(critical_rules)} hard constraint rules")
    
    if flexible_rules:
        pipeline.constraint_reasoning_agent.soft_agent.set_soft_rules(flexible_rules)
        print(f"[Fixture] Loaded {len(flexible_rules)} soft constraint rules")
    
    return pipeline
