# dataset_ops Module

データセット処理を一元化する統一 API。

## 概要

YAMLベースのシナリオデータセットに対して、3つの独立した処理を提供します：

1. **split_all()** - シナリオを per-scenario フォルダに分割
2. **normalize_results_csvs()** - 評価結果CSVを正規化
3. **normalize_yaml_quotes()** - YAML の引用符を整理

## インストール

依存: `ruamel.yaml`

```bash
conda install -c conda-forge "ruamel.yaml>=0.18.0"
```

## 使用例

### CLI 経由（推奨）

```bash
# シナリオ分割
python constraint-aware-iot-control/evaluation/cli/run_dataset_ops.py split \
  --datasets-root constraint-aware-iot-control/evaluation/datasets/auto_scenarios_sets \
  --scenarios-root constraint-aware-iot-control/evaluation/evaluation_scenarios/auto_scenarios_sets

# CSV整形
python constraint-aware-iot-control/evaluation/cli/run_dataset_ops.py normalize-csvs --root constraint-aware-iot-control/evaluation/outputs

# 引用符正規化
python constraint-aware-iot-control/evaluation/cli/run_dataset_ops.py normalize-quotes --root constraint-aware-iot-control/evaluation/datasets/auto_scenarios_sets
```

## トラブルシューティング

### `ModuleNotFoundError: No module named 'ruamel'`

```bash
conda install -c conda-forge "ruamel.yaml>=0.18.0"
```

## 関連ドキュメント

- [DATASET_OPERATIONS_GUIDE.md](../../../DATASET_OPERATIONS_GUIDE.md) - 全操作の統合ガイド
- [evaluation/COMMANDS.md](../COMMANDS.md) - 評価実行コマンド一覧
