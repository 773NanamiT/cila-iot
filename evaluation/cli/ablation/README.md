# Ablation Evaluation (v7.2)

This experiment compares four backend configurations for constraint inference:

- Condition A: hard=LLM-direct, soft+consistency=LLM-direct
- Condition B: hard=src,        soft+consistency=LLM-direct
- Condition C: hard=LLM-direct, soft+consistency=src
- Condition D: hard=src,        soft+consistency=src (baseline)

**デフォルトで全4条件を一度に実行し、同一タイムスタンプ配下に結果を出力します。**

Outputs follow the unified structure:
```
evaluation/results/ablation_evaluation/{YYYYMMDD}/{HHMMSS}/
├── hard_llm__softcons_llm/   # Condition A
├── hard_src__softcons_llm/   # Condition B
├── hard_llm__softcons_src/   # Condition C
└── hard_src__softcons_src/   # Condition D
```

## Usage

```bash
# From v7.2 root - 全4条件を一度に実行（デフォルト）
python3 evaluation/experiments/ablation_evaluation/run.py --range s001-s003

# 特定条件のみ実行したい場合
python3 evaluation/experiments/ablation_evaluation/run.py --range s001-s003 --conditions A,D
```

## Notes
- Soft/consistency LLM-direct uses evaluation/prompts to drive decisions.
- Hard LLM-direct is toggled via env `CILA_HARD_BACKEND=LLM` (src backend uses default detectors).
- No changes to src detectors are required; evaluation scripts orchestrate backends.
