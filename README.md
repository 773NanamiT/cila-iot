# CILA-IoT: Constraint-Aware LLM Agents for Natural Language IoT Control

This repository contains the reference implementation and the evaluation
dataset for the paper:

> **Design of Constraint-Aware LLM Agents for Natural Language IoT Control**
> Nanami Takita and Donghui Lin, Okayama University.

CILA-IoT (**C**onstraint-aware, **I**ntent-preserving **L**LM-based **A**djustment for
**IoT**) is an LLM agent framework that translates a user's natural-language
request into a **safe, consistent, and executable** set of IoT device operations.
The core idea is to **assign a different reasoning method to each constraint
type**: hard and soft constraints are checked by deterministic, program-based
rule evaluation, whereas consistency constraints are handled through
Chain-of-Thought (CoT) reasoning by the LLM.

---

## Key idea

In a smart-home environment, controlling multiple heterogeneous devices from a
single natural-language request can lead to safety, privacy, comfort, energy, and
device-interaction problems. CILA-IoT organizes system constraints into three
layers and processes each with the reasoning method best suited to it:

| Constraint type | What it governs | Policy on violation | Reasoning method |
|---|---|---|---|
| **Hard** | Mandatory safety / privacy prohibitions (e.g. no camera in privacy mode, no closed window during a fire) | **Reject** | Program-based rule evaluation (deterministic) |
| **Soft** | Comfort / energy-efficiency recommendations (e.g. humidifier under high humidity) | **Adjust** | Program-based rule evaluation (deterministic) |
| **Consistency** | Cross-device / environment conflicts and dependencies (e.g. cooling with an open window) | **Adjust** | LLM Chain-of-Thought (stepwise) reasoning |

When a request satisfies all constraints it is executed directly; otherwise the
system either rejects it (hard violation) or generates an **intention-preserving
alternative plan** together with a natural-language explanation.

---

## Architecture

The pipeline consists of three sequential phases coordinated through a
centralized blackboard:

1. **Phase 1 — Request Understanding.** Normalizes the input, parses the natural
   language into a structured JSON command array (LLM parsing with a rule-based
   regex fallback), collects real-time environment/device states, and extracts
   the user's primary/secondary intent into a unified *Task Specification*.
2. **Phase 2 — Constraint Reasoning.** Evaluates the Task Specification with the
   hard, soft, and consistency constraint agents and returns one of `accept`,
   `reject`, or `adjust`.
3. **Phase 3 — Adjustment and Selection.** When the decision is `reject` or
   `adjust`, generates alternative command candidates, refines them in an
   iterative loop (re-checked by Phase 2), and selects the best
   intention-preserving plan.

See `CONSTRAINT_EVALUATION_METHOD.md` and `docs/` for the detailed design.

---

## Repository structure

```text
cila-iot/
├── src/cila/                     # Framework implementation
│   ├── agent/                    # 3-phase multi-agent pipeline (orchestration, understanding, reasoning)
│   ├── constraints/              # hard / soft / consistency evaluators (program + LLM variants)
│   ├── prompts/                  # Prompt templates (intent, command parsing, resolvers, CoT)
│   ├── resolution/               # Alternative-plan generation / resolution
│   ├── config/                   # Device, rule, environment, and optimization configs
│   └── utils/                    # LLM adapter, usage tracking, I/O helpers
├── eval/                         # Evaluation pipeline used for the paper experiments
│   ├── scripts/                  # run_eval_with_detailed_logs.py, run_abcd_comparative.py, reports
│   ├── llm_judge/                # Optional LLM-as-judge scoring
│   └── error_analysis/           # Manual error-labeling templates
├── evaluation/                   # Ablation backends + prompts + dataset
│   ├── evaluation_scenarios/
│   │   └── auto_scenarios_sets/  # 160 evaluation scenarios (s001 … s160)  ← the dataset
│   ├── prompts/                  # Consistency/hard/soft prompts (direct vs CoT) for the ablation
│   └── cli/ablation/             # LLM-backend clients for the LLM-zero / LLM-zero-CoT configs
├── scripts/run_scenario.py       # Run a single scenario for quick inspection
├── paper_results/                # Summary metrics backing the paper's tables (RQ1–RQ3)
├── tests/                        # Unit / integration / scenario tests
├── docs/                         # Implementation documentation
├── COMPARATIVE_EVALUATION_GUIDE.md
└── CONSTRAINT_EVALUATION_METHOD.md
```

> The evaluation dataset (160 scenarios) ships with the framework under
> `evaluation/evaluation_scenarios/auto_scenarios_sets/`, so this repository is
> self-contained for reproducing the experiments.

---

## Requirements

- Python 3.10 or newer
- An OpenAI API key (the experiments in the paper use `gpt-4.1-nano`; the
  framework also supports `gpt-4o-mini` and `gpt-4.1-mini`)

Python dependencies:

```bash
pip install -r requirements.txt
```

---

## Installation

```bash
git clone <your-repository-url>
cd cila-iot

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements.txt

# Configure your API key
cp .env.example .env
# then edit .env and set OPENAI_API_KEY=sk-...
```

The framework reads `OPENAI_API_KEY` from the `.env` file in the project root.

---

## Quick start

Run a single scenario end-to-end and print the result:

```bash
python scripts/run_scenario.py --scenario s084
```

Or drive the pipeline programmatically:

```python
from src.cila.agent.orchestration.pipeline import CILAPipeline

pipeline = CILAPipeline(use_llm_command_parsing=True)
# See scripts/run_scenario.py for how scenario YAML files are loaded and passed in.
```

---

## Reproducing the paper experiments

### The dataset

The dataset contains **160 scenarios** designed to cover hard, soft, and
consistency constraints occurring individually and in combination:

| Group | Scenarios |
|---|---|
| Hard-constraint violations | 60 |
| Soft-constraint violations | 60 |
| Consistency-constraint violations | 60 |
| Violations across all three types simultaneously | 40 |
| Normal cases (no violation) | 30 |

(Scenarios overlap across constraint types, so the rows sum to more than 160.)
Each scenario provides a natural-language request, environment settings (time,
temperature, humidity, privacy/meeting mode, etc.), device on/off states, the
applicable constraint rules, and gold labels for the expected violations and
device operations.

### Constraint-evaluation configurations (ablation)

The paper compares four configurations that differ in how each constraint type
is evaluated. They correspond to the variants in
`COMPARATIVE_EVALUATION_GUIDE.md`:

| Paper name | Variant | Hard | Soft | Consistency |
|---|---|---|---|---|
| LLM-zero | A | LLM (zero-shot) | LLM (zero-shot) | LLM (direct, one-step) |
| LLM-zero/CoT | B | LLM (zero-shot) | LLM (zero-shot) | LLM (CoT, stepwise) |
| Rule-zero | C | Program rules | Program rules | LLM (direct, one-step) |
| **Rule-CoT (Proposed)** | **D** | **Program rules** | **Program rules** | **LLM (CoT, stepwise)** |

The four configurations are selected via `run_abcd_comparative.py`, which sets
backend environment variables (`CILA_HARD_BACKEND`, `CILA_SOFT_BACKEND`,
`CILA_CONS_PROMPT_MODULE`) on the same `src/` code for each variant — no separate
code path per variant.

### Running the evaluation

Run all four configurations over all 160 scenarios (the main ablation):

```bash
cd eval/scripts
python run_abcd_comparative.py            # runs A, B, C, D
```

Useful options:

```bash
# A subset of scenarios and/or variants
python run_abcd_comparative.py --range s001-s030
python run_abcd_comparative.py --variants C D
```

Run a single configuration (the proposed Rule-CoT corresponds to the default
program-rule + CoT backends):

```bash
python run_eval_with_detailed_logs.py --range s001-s030          # add --visualize for plots
```

Outputs are written under `eval/logs/run_<YYYYMMDD>_<HHMMSS>/`
(`run_summary.csv`, `metrics.json`, per-scenario JSON) and report bundles under
`eval/reports/`. Optional rubric scoring is produced by `eval/llm_judge/`.
A single scenario can be inspected quickly with `python scripts/run_scenario.py
--scenario s084`. See `eval/README.md` and `eval/EVALUATION_MASTER_GUIDE.md` for
the full workflow.

> Generated outputs (`eval/logs/`, `eval/reports/`, `results/`) are git-ignored;
> they are recreated when you run the evaluation.

> **Note:** results depend on the LLM backend and may vary slightly between runs.

### Results behind the paper

The summary metrics that back Tables I–IV (per-constraint Precision/Recall/F1 and
per-scenario scoreboards) are committed under [`paper_results/`](paper_results/),
organized by configuration (`nano/A`–`nano/D` for RQ1/RQ2 and `rq3_models/` for
RQ3). See [`paper_results/README.md`](paper_results/README.md) for the
config-to-table mapping. Verbose per-scenario transcripts are omitted (large and
regenerable).

---

## Dataset format

Each scenario is a directory (e.g. `s084/`) containing:

| File | Contents |
|---|---|
| `scenario.yaml` | Full scenario definition: name, description, user intent, command(s), applicable constraints, expected evaluation, and gold labels |
| `user_request.yaml` | The natural-language user request and intent |
| `env.yaml` | Environment variables (time, temperature, humidity, brightness, wind, privacy/meeting/fire modes, presence) |
| `states.yaml` | Initial on/off (or open/closed) state of each device |
| `devices.yaml` | Devices available in the scenario and their valid actions |
| `critical_rules.yaml` | Hard-constraint rules (H1–H10) applicable to the scenario |
| `flexible_rules.yaml` | Soft-constraint rules (S1–S10) |
| `consistency_rules.yaml` | Consistency-constraint definitions (C1–C3) |
| `gold.yaml` | Gold labels: violated constraints and expected device operations |
| `logs/` | (optional) execution logs from prior runs |

**Example — `s084` (`scenario.yaml`):**

```yaml
ScenarioID: S084
Name: "オフィスでの快適調整"            # Comfort adjustment in an office
UserIntent: "部屋の温度を下げつつ、湿度も上げたいと考えている。"
UserCommands:
  - "窓を開けて、エアコンの冷房も入れて、加湿器もつけて"   # open window + cool A/C + humidifier
ConstraintEvaluation:
  HardViolation: false
  SoftViolation: false
  ConsistencyViolation: true        # C3: opening the window destabilizes cooling/humidity
GoldLabels:
  ViolatedConstraints:
    Consistency: [C3]
```

### Constraint catalog

- **Hard (H1–H10):** e.g. no camera/microphone in privacy mode; no locked
  door / no closed window during a fire alarm; no window when outdoor wind ≥ 10;
  no humidifier when humidity ≥ 75%; quiet hours for speaker/sprinkler; no robot
  vacuum in meeting mode; no heater when no one is present.
- **Soft (S1–S10):** e.g. dehumidifier under low humidity; humidifier when
  humidity is already adequate; lighting when bright/unoccupied; A/C cooling when
  the room is already cool; etc.
- **Consistency (C1–C3):**
  - **C1 — State Impact Conflict:** requested device states cannot co-exist.
  - **C2 — Direct Environment Impact Conflict:** opposite effects on the same
    environment variable (e.g. humidify and dehumidify together).
  - **C3 — Indirect Environment Impact Conflict:** conflicts mediated by
    environment dependencies (e.g. cooling strongly while keeping high humidity).

---

## Citation

If you use this code or dataset, please cite:

```bibtex
@inproceedings{takita2026cila,
  title     = {Design of Constraint-Aware LLM Agents for Natural Language IoT Control},
  author    = {Takita, Nanami and Lin, Donghui},
  booktitle = {Proceedings of the IEEE/WIC/ACM International Conference on
               Web Intelligence and Intelligent Agent Technology (WI-IAT)},
  year      = {2026}
}
```

<!-- TODO: update the BibTeX entry with the final volume/pages/DOI once published. -->

---

## License

<!-- TODO: choose and add a license (e.g. MIT) before publishing, and include a LICENSE file. -->

## Contact

- Nanami Takita — `pvyi7zxt@s.okayama-u.ac.jp`
- Donghui Lin — `lindh@okayama-u.ac.jp`
