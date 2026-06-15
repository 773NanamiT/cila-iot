import os
import yaml
from typing import Any, Dict, Optional

DEFAULT_CONFIG_PATH = os.path.join(os.path.dirname(__file__), 'optimization.yaml')


def load_yaml(path: str) -> Dict[str, Any]:
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f) or {}
    except FileNotFoundError:
        return {}


def get_optimization_config(path: Optional[str] = None) -> Dict[str, Any]:
    cfg_path = path or os.getenv('CILA_OPT_CONFIG', DEFAULT_CONFIG_PATH)
    data = load_yaml(cfg_path)
    # デフォルトのフォールバック
    return {
        'optimization': {
            'max_iterations': data.get('optimization', {}).get('max_iterations', 3),
            'recommenders': {
                'max_agents': data.get('optimization', {}).get('recommenders', {}).get('max_agents', 2),
                'max_candidates_per_agent': data.get('optimization', {}).get('recommenders', {}).get('max_candidates_per_agent', 3),
                'agent_timeouts_ms': data.get('optimization', {}).get('recommenders', {}).get('agent_timeouts_ms', 2000),
            }
        },
        'ranker': {
            'hard_feasible_weight': data.get('ranker', {}).get('hard_feasible_weight', 1.0),
            'soft_score_weight': data.get('ranker', {}).get('soft_score_weight', 0.5),
            'consistency_penalty': data.get('ranker', {}).get('consistency_penalty', 0.3),
            'min_accept_score': data.get('ranker', {}).get('min_accept_score', 0.0),
        }
    }
