# log_formatter.py
def format_log_entry(
    timestamp: str,
    user_command: str,
    parsed: dict,
    env: dict,
    states: dict,
    critical_conflict: dict = None,
    critical_resolution: dict = None,
    flexible_conflict_result: dict = None,
    conflict_type_classification: dict = None,
    general_resolution: dict = None,
    initial_evaluation: dict = None,
    final_evaluation: dict = None,
) -> dict:
    """
    実行ログの内容を統一形式で構築する。
    旧仕様・新仕様の両方に対応。
    """
    return {
        "timestamp": timestamp,
        "user_command": user_command,
        "parsed": parsed,
        "env": env,
        "states": states,
        "critical_conflict": critical_conflict,
        "critical_resolution": critical_resolution,
        "flexible_conflict_result": flexible_conflict_result,
        "conflict_type_classification": conflict_type_classification,
        "general_resolution": general_resolution,
        "initial_evaluation": initial_evaluation,
        "final_evaluation": final_evaluation,
    }
