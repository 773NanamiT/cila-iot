# Metrics Module

Evaluation metrics calculation and generation for Constraint-Aware LLM Agent.

## Folder Structure

```
metrics/
├── core/                         # Core metrics calculation
│   ├── metrics_utils.py          # Common utilities (binary metrics, I/O)
│   ├── detection_metrics.py      # Constraint detection evaluation (hard/soft/cons)
│   └── constraint_accuracy_metrics.py  # Constraint accuracy evaluation
│
├── generation/                   # Metrics generation
│   ├── metrics_factory.py        # Unified interface for generating all metrics
│   └── generate_metrics_from_combined.py # Standalone CLI script
│
├── legacy/                       # Legacy modules (deprecated, kept for compatibility)
│   ├── compute_classification_metrics.py
│   ├── evaluator_excel.py
│   └── metrics_to_excel.py
│
└── export/                       # Excel export utilities
    └── excel_utils.py
```

## Core API

### Detection Metrics
Evaluates how well the system detects constraint violations.

```python
from evaluation.metrics.core import compute_detection_metrics

rows = load_combined(csv_path)
detection = compute_detection_metrics(rows)
# Returns: {
#   'hard': {'hard_tp': 10, 'hard_fp': 2, ..., 'hard_f1': 0.857},
#   'soft': {'soft_tp': 8, ...},
#   'cons': {'cons_tp': 6, ...}
# }
```

### Constraint Accuracy Metrics
Evaluates the accuracy of constraint judgments across all three constraint types.

```python
from evaluation.metrics.core import compute_constraint_accuracy_metrics

accuracy = compute_constraint_accuracy_metrics(rows)
# Returns: {
#   'accuracy_tp': 5,
#   'accuracy_fp': 0,
#   'accuracy_fn': 2,
#   'accuracy_tn': 0,
#   'accuracy_precision': 1.0,
#   'accuracy_recall': 0.714,
#   'accuracy_f1': 0.833
# }
```

### Factory API
Generate all metrics at once.

```python
from evaluation.metrics.generation import generate_all_metrics
from pathlib import Path

combined_csv = Path("evaluation/outputs/runs/20251208_041307/combined_results.csv")
out_dir = Path("evaluation/outputs/runs/20251208_041307")

generate_all_metrics(combined_csv, out_dir)
# Produces:
# - out_dir/detection/hard.csv
# - out_dir/detection/soft.csv
# - out_dir/detection/cons.csv
# - out_dir/constraint_accuracy/constraint_accuracy.csv
```

## Usage Examples

### Running Evaluation (Automatic Metrics Generation)
```bash
cd constraint-aware-iot-control
python evaluation/cli/run_evaluate.py --range s001-s010
# Automatically generates metrics in evaluation/outputs/runs/<ts>/
```

### Generating Metrics from Existing Combined CSV
```bash
python evaluation/metrics/generation/generate_metrics_from_combined.py \
  --combined evaluation/outputs/runs/20251208_041307/combined_results_20251208_041339.csv \
  --outdir evaluation/outputs/runs/20251208_041307
```

### Programmatic Usage
```python
from evaluation.metrics import (
    generate_all_metrics,
    compute_detection_metrics,
    compute_constraint_accuracy_metrics,
    load_combined,
)

# Load results
rows = load_combined("combined_results.csv")

# Compute individual metrics
detection = compute_detection_metrics(rows)
accuracy = compute_constraint_accuracy_metrics(rows)

# Or use factory for all metrics
generate_all_metrics(Path("combined_results.csv"), Path("output_dir"))
```

## Metrics Explained

### Detection Metrics (hard/soft/cons)
- **TP (True Positive)**: Correctly detected violation
- **FP (False Positive)**: Incorrectly reported violation
- **FN (False Negative)**: Missed violation
- **TN (True Negative)**: Correctly identified no violation
- **Precision**: TP / (TP + FP) - How many reported violations are correct?
- **Recall**: TP / (TP + FN) - How many actual violations were detected?
- **F1**: 2 × Precision × Recall / (Precision + Recall) - Harmonic mean

### Constraint Accuracy Metrics
Evaluates whether the system correctly judges constraint violations across all constraint types at the scenario level.
- **Gold**: Always True (we evaluate all scenarios)
- **Pred**: True only when hard_pred==hard_gold AND soft_pred==soft_gold AND cons_pred==cons_gold

This represents the system's ability to accurately judge constraint violations in each scenario.

## Evaluation Axes

The constraint judgment system is evaluated along three dimensions:

### 1. Necessity (Detection) ✅ Implemented
Evaluates whether the system correctly detects constraint violations.
- **Axes**: Hard constraint, Soft constraint, Consistency constraint
- **Auto**: Compares predictions with gold labels
- **Output**: `detection/{hard,soft,cons}.csv`

### 2. Accuracy (Overall Judgment) ✅ Implemented
Evaluates whether all three constraint predictions are correct for each scenario.
- **Metric**: Accuracy of combined constraint judgment
- **Auto**: True only when all 3 constraints are correctly predicted
- **Output**: `constraint_accuracy/constraint_accuracy.csv`

### 3. Resolvability ⚠️ Planned
Evaluates whether the proposed adjustments resolve the detected constraints.
- **Template**: Auto-generated list for human evaluation
- **Human**: Review proposals and label resolution effectiveness (True/False)
- **Compute**: Count TP/FP/FN/TN from human labels
- **Output**: `adjustment_resolvability.csv` (after human evaluation)

### 4. Intent Preservation ⚠️ Planned
Evaluates whether the adjusted results preserve the user's original intent.
- **Template**: Auto-generated list for human evaluation
- **Human**: Compare original intent with system output (True/False)
- **Compute**: Count TP/FP/FN/TN from human labels
- **Output**: `adjustment_intent_preservation.csv` (after human evaluation)

## Backward Compatibility

Legacy modules are kept in `legacy/` for backward compatibility:
- `compute_classification_metrics.py`: Old classification metrics
- `evaluator_excel.py`: Old Excel evaluation
- `metrics_to_excel.py`: Old Excel export

These are not actively maintained. Use the `core` and `generation` modules instead.
