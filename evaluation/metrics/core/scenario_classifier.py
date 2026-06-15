#!/usr/bin/env python3
"""
Utilities for classifying scenarios based on their metadata and constraint evaluations.

This module provides functions to extract classification information from scenario files
and group scenarios by various categories (ViolationType, Difficulty, etc.).
"""

from pathlib import Path
from typing import Dict, List, Optional
from functools import lru_cache
import yaml


def load_scenario_yaml(scenario_id: str, scenarios_dir: Path) -> Optional[Dict]:
    """
    Load a scenario YAML file by its ID.
    
    Args:
        scenario_id: Scenario ID (e.g., 'S001')
        scenarios_dir: Base directory containing scenario YAML files
        
    Returns:
        Dictionary with scenario data, or None if file not found
    """
    scenario_file = scenarios_dir / f"{scenario_id}.yaml"
    if not scenario_file.exists():
        return None
    
    try:
        with open(scenario_file, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except Exception as e:
        print(f"Warning: Failed to load {scenario_file}: {e}")
        return None


@lru_cache(maxsize=1)
def load_scenario_index(scenarios_dir: Path) -> Optional[Dict]:
    """
    Load precomputed scenario index (analysis_outputs/scenario_index.yaml) if available.

    This index contains authoritative metadata (e.g., ViolationTypes) per scenario and
    should be preferred over inferring from each scenario YAML.
    """
    index_path = scenarios_dir / "_meta" / "analysis_outputs" / "scenario_index.yaml"
    if not index_path.exists():
        return None
    try:
        with open(index_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except Exception as e:
        print(f"Warning: Failed to load scenario_index: {index_path}: {e}")
        return None


def _normalize_violation_type(label: str) -> Optional[str]:
    if not label:
        return None
    normalized = str(label).strip().lower()
    mapping = {
        "hard": "Hard",
        "soft": "Soft",
        "consistency": "Consistency",
        "none": "None",
    }
    return mapping.get(normalized)


def _violation_labels_from_index(scenario_id: str, scenarios_dir: Path) -> List[str]:
    index = load_scenario_index(scenarios_dir)
    if not index:
        return []
    scenarios = index.get("Scenarios", {})
    meta = scenarios.get(scenario_id, {}) if isinstance(scenarios, dict) else {}
    vtypes = meta.get("ViolationTypes") or []
    labels: List[str] = []
    if isinstance(vtypes, list):
        for v in vtypes:
            norm = _normalize_violation_type(v)
            if norm:
                labels.append(norm)
    else:
        norm = _normalize_violation_type(vtypes)
        if norm:
            labels.append(norm)
    return labels


def get_violation_type(scenario_data: Dict) -> str:
    """
    Determine a single ViolationType from raw scenario data (legacy fallback).
    
    Priority:
    - "Hard" if HardViolation is True
    - "Soft" if SoftViolation is True (and no Hard)
    - "Consistency" if ConsistencyViolation is True (and no Hard/Soft)
    - "None" if no violations
    """
    if not scenario_data:
        return "Unknown"
    eval_data = scenario_data.get("ConstraintEvaluation", {})
    if eval_data.get("HardViolation"):
        return "Hard"
    if eval_data.get("SoftViolation"):
        return "Soft"
    if eval_data.get("ConsistencyViolation"):
        return "Consistency"
    return "None"


def get_violation_labels(scenario_id: str, scenarios_dir: Path) -> List[str]:
    """
    Get ViolationType labels for a scenario.

    Prefers precomputed analysis outputs (scenario_index.yaml) and falls back to
    inferring from each scenario YAML when the index is unavailable.
    Returns zero, one, or multiple labels (e.g., Hard + Soft) depending on metadata.
    """
    labels = _violation_labels_from_index(scenario_id, scenarios_dir)
    if labels:
        return labels
    fallback = get_violation_type(load_scenario_yaml(scenario_id, scenarios_dir))
    norm = _normalize_violation_type(fallback)
    return [norm] if norm else ["Unknown"]


def group_rows_by_violation_type(rows: List[Dict[str, str]], scenarios_dir: Path) -> Dict[str, List[Dict[str, str]]]:
    """
    Group result rows by ViolationType.
    
    This uses the precomputed scenario index when available so that updated
    dataset analyses (multi-label ViolationTypes) are respected.
    """
    groups = {
        "Hard": [],
        "Soft": [],
        "Consistency": [],
        "None": [],
        "Unknown": [],
    }

    for row in rows:
        scenario_id = (row.get("scenario_id") or "").upper()
        if not scenario_id:
            groups["Unknown"].append(row)
            continue

        labels = get_violation_labels(scenario_id, scenarios_dir)
        if not labels:
            labels = ["Unknown"]

        seen = set()
        for label in labels:
            if label not in groups:
                label = "Unknown"
            if label in seen:
                continue
            groups[label].append(row)
            seen.add(label)

    return groups


def get_violation_count(scenario_id: str, scenarios_dir: Path) -> int:
    """
    Get the number of violating constraints in a scenario.
    
    Counts how many of the three constraint types (hard, soft, consistency) 
    are violated based on the gold.yaml file.
    
    Expected gold.yaml format (in evaluation_scenarios):
        violations:
          hard: true/false
          soft: true/false
          consistency: true/false
    
    Args:
        scenario_id: Scenario ID (e.g., 's001' or 'S001')
        scenarios_dir: Base directory containing scenario folders (e.g., evaluation_scenarios/auto_scenarios_sets)
        
    Returns:
        Number of violated constraints (0-3)
    """
    # Normalize scenario_id
    normalized_id = scenario_id.lower() if isinstance(scenario_id, str) else str(scenario_id).lower()
    # Remove leading 's' if present for consistency
    if normalized_id.startswith('s'):
        id_num = normalized_id[1:]
    else:
        id_num = normalized_id
    
    # Try to find scenario folder
    possible_dirs = [
        scenarios_dir / normalized_id / "gold.yaml",
        scenarios_dir / f"s{id_num}" / "gold.yaml",
    ]
    
    for gold_file in possible_dirs:
        if not gold_file.exists():
            continue
            
        try:
            with open(gold_file, "r", encoding="utf-8") as f:
                gold_data = yaml.safe_load(f)
                if not isinstance(gold_data, dict):
                    continue
                
                # Check for 'violations' key (evaluation_scenarios format)
                if "violations" in gold_data:
                    violations = gold_data["violations"]
                    if isinstance(violations, dict):
                        count = 0
                        for key in ["hard", "soft", "consistency", "cons"]:
                            if key in violations:
                                val = violations[key]
                                if isinstance(val, bool):
                                    if val:
                                        count += 1
                                elif isinstance(val, str):
                                    if val.lower() in ["true", "yes", "1"]:
                                        count += 1
                        return count
                
                # Fallback: check for direct keys (datasets format)
                count = 0
                for key in ["hard", "soft", "consistency", "cons", "hard_violation", "soft_violation", "consistency_violation"]:
                    if key in gold_data:
                        val = gold_data[key]
                        if isinstance(val, bool):
                            if val:
                                count += 1
                        elif isinstance(val, str):
                            if val.lower() in ["true", "yes", "1"]:
                                count += 1
                if count > 0:
                    return count
        except Exception as e:
            continue
    
    # Couldn't determine from files
    return 0


def group_rows_by_violation_count(rows: List[Dict[str, str]], scenarios_dir: Path) -> Dict[str, List[Dict[str, str]]]:
    """
    Group result rows by the number of violating constraints.
    
    Args:
        rows: List of result dictionaries from combined CSV
        scenarios_dir: Directory containing scenario files
        
    Returns:
        Dictionary with violation count as keys (e.g., "0", "1", "2", "3", "Unknown"):
        {
            "0": [...],  # No violations
            "1": [...],  # 1 constraint violated
            "2": [...],  # 2 constraints violated
            "3": [...],  # All 3 constraints violated
            "Unknown": [...],  # Could not determine
        }
    """
    groups = {
        "0": [],
        "1": [],
        "2": [],
        "3": [],
        "Unknown": [],
    }
    
    for row in rows:
        scenario_id = (row.get("scenario_id") or "").lower()
        if not scenario_id:
            groups["Unknown"].append(row)
            continue
        
        count = get_violation_count(scenario_id, scenarios_dir)
        count_key = str(count) if count in [0, 1, 2, 3] else "Unknown"
        groups[count_key].append(row)
    
    return groups


__all__ = [
    "load_scenario_yaml",
    "load_scenario_index",
    "get_violation_type",
    "get_violation_labels",
    "group_rows_by_violation_type",
    "get_violation_count",
    "group_rows_by_violation_count",
]
