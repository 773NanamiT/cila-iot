"""
Best Proposal Selector

REJECT/ADJUST状態に応じて、最適な最終提案を選択する。

- REJECT（ハード制約違反）: 制約を満たさない場合は、ユーザ要求と異なる代替コマンドを選択
- ADJUST（ソフト/整合性違反）: 複数提案から最も適切なものを選択

実装戦略：
  1. 全ての最適化反復結果（iterations）から制約評価情報を抽出
  2. 最も制約満足度が高い案を選択
  3. 同点の場合は、ソフトスコアが高い案を選択
  4. 整合性レベルも考慮
"""

from typing import List, Dict, Any, Optional, Tuple
from ..blackboard import (
    OptimizationIterationMsg,
    CandidatePlanMsg,
)


class BestProposalSelector:
    """最適な最終提案を選択するヘルパークラス"""

    @staticmethod
    def select_best_proposal(
        iterations: List[OptimizationIterationMsg],
        candidates: List[CandidatePlanMsg],
        decision_type: str,  # "REJECT" or "ADJUST"
        original_commands: Optional[List[Dict[str, Any]]] = None,
    ) -> Tuple[Optional[CandidatePlanMsg], str]:
        """
        最適な最終提案を選択。

        Args:
            iterations: 最適化反復リスト
            candidates: 候補案リスト
            decision_type: "REJECT" または "ADJUST"
            original_commands: 元のコマンド（REJECT時に異なる案を選択するため）

        Returns:
            (selected_candidate, selection_reason)
        """
        # iterationsが空か、candidatesもない場合
        if not iterations and not candidates:
            return None, "No candidates available"
        
        # iterationsが空の場合はcandidatesから選択
        if not iterations:
            if candidates:
                # 制約満足度を考慮して最適な候補を選択
                best_candidate = _select_best_from_candidates(candidates, decision_type, original_commands)
                if best_candidate:
                    return best_candidate, f"Selected best candidate: {best_candidate.rationale}"
                # フォールバック：最初の候補
                return candidates[0], "Selected first candidate (no iterations)"
            return None, "No candidates available"

        # 各候補案ごとに最良の反復結果を抽出
        best_by_plan = {}
        for iteration in iterations:
            plan_id = iteration.candidate_plan.plan_id
            
            if plan_id not in best_by_plan:
                best_by_plan[plan_id] = iteration
            else:
                # 既に同じプランIDがある場合は、より良い結果を選択
                existing = best_by_plan[plan_id]
                if _is_better_result(iteration, existing):
                    best_by_plan[plan_id] = iteration

        if decision_type == "REJECT":
            # REJECT: ユーザ要求と異なる代替コマンドを選択
            # 戦略：制約を最も多く満たす案を選択
            selected = _select_constraint_aware(best_by_plan, prefer_different=True, original=original_commands)
            if selected:
                reason = f"Alternative command (constraint-aware): {selected.candidate_plan.rationale}"
                return selected.candidate_plan, reason
            # フォールバック：候補案から選択
            if candidates:
                best_candidate = _select_best_from_candidates(candidates, decision_type, original_commands)
                if best_candidate:
                    return best_candidate, f"Fallback to candidate: {best_candidate.rationale}"
            return None, "No valid alternative found"

        elif decision_type == "ADJUST":
            # ADJUST: 複数提案から最適なものを選択
            # 戦略：制約満足度を優先
            selected = _select_constraint_aware(best_by_plan, prefer_different=False)
            if selected:
                reason = f"Best proposal (constraint-optimized): {selected.candidate_plan.rationale}"
                return selected.candidate_plan, reason
            # フォールバック：候補案から選択
            if candidates:
                best_candidate = _select_best_from_candidates(candidates, decision_type, original_commands)
                if best_candidate:
                    return best_candidate, f"Fallback to candidate: {best_candidate.rationale}"
            return None, "No valid proposal found"

        else:
            # デフォルト
            selected = _select_constraint_aware(best_by_plan)
            if selected:
                reason = f"Best available proposal: {selected.candidate_plan.rationale}"
                return selected.candidate_plan, reason
            return None, "No candidates available"


def _select_best_from_candidates(
    candidates: List[CandidatePlanMsg],
    decision_type: str,
    original_commands: Optional[List[Dict[str, Any]]] = None,
) -> Optional[CandidatePlanMsg]:
    """
    候補案から最適なものを選択。反復結果がない場合のフォールバック。

    Args:
        candidates: 候補案リスト
        decision_type: "REJECT" または "ADJUST"
        original_commands: 元のコマンド

    Returns:
        最適な CandidatePlanMsg、またはNone
    """
    if not candidates:
        return None
    
    # REJECTの場合は元のコマンドと異なる案を優先
    if decision_type == "REJECT" and original_commands:
        for candidate in candidates:
            if not _commands_equal(candidate.commands, original_commands):
                return candidate
    
    # 最初の候補を返す（フォールバック）
    return candidates[0] if candidates else None


def _is_better_result(iter1: OptimizationIterationMsg, iter2: OptimizationIterationMsg) -> bool:
    """
    iter1 が iter2 より良い結果かを判定。

    制約満足度が高い順に優先。
    """
    eval1 = iter1.re_evaluation_result
    eval2 = iter2.re_evaluation_result

    # 制約報告から満足度を抽出
    hard1 = eval1.hard_report.is_feasible if hasattr(eval1, 'hard_report') else False
    hard2 = eval2.hard_report.is_feasible if hasattr(eval2, 'hard_report') else False

    soft1 = eval1.soft_report.is_satisfied if hasattr(eval1, 'soft_report') else True
    soft2 = eval2.soft_report.is_satisfied if hasattr(eval2, 'soft_report') else True

    cons1_level = eval1.cons_report.severity_level if hasattr(eval1, 'cons_report') else 'unknown'
    cons2_level = eval2.cons_report.severity_level if hasattr(eval2, 'cons_report') else 'unknown'

    # ハード制約を最優先
    if hard1 != hard2:
        return hard1  # True > False
    
    # ソフト制約を次優先
    if soft1 != soft2:
        return soft1  # True > False
    
    # 整合性レベルを3番目
    level_priority = {'none': 0, 'minor': 1, 'moderate': 2, 'severe': 3, 'unknown': 4}
    cons1_priority = level_priority.get(cons1_level, 4)
    cons2_priority = level_priority.get(cons2_level, 4)
    
    return cons1_priority < cons2_priority  # 低いほど良い


def _select_constraint_aware(
    best_by_plan: Dict[str, OptimizationIterationMsg],
    prefer_different: bool = False,
    original: Optional[List[Dict[str, Any]]] = None,
) -> Optional[OptimizationIterationMsg]:
    """
    制約満足度を考慮して最適な提案を選択。

    Args:
        best_by_plan: プランID -> 最良反復結果 のマッピング
        prefer_different: True の場合、元のコマンドと異なる案を優先
        original: 元のコマンド

    Returns:
        最適な OptimizationIterationMsg、またはNone
    """
    if not best_by_plan:
        return None

    # 制約満足度でランク付け
    ranked = sorted(
        best_by_plan.values(),
        key=lambda x: (
            # ハード制約を最優先
            not (x.re_evaluation_result.hard_report.is_feasible if hasattr(x.re_evaluation_result, 'hard_report') else False),
            # ソフト制約を次
            not (x.re_evaluation_result.soft_report.is_satisfied if hasattr(x.re_evaluation_result, 'soft_report') else True),
            # 整合性レベルを3番目（低いほど良い）
            _get_severity_priority(
                x.re_evaluation_result.cons_report.severity_level if hasattr(x.re_evaluation_result, 'cons_report') else 'unknown'
            ),
        ),
    )

    if prefer_different and original:
        # 元のコマンドと異なる案を優先
        for item in ranked:
            if not _commands_equal(item.candidate_plan.commands, original):
                return item
        # 異なる案がない場合は最良案を返す
        return ranked[0] if ranked else None

    return ranked[0] if ranked else None


def _get_severity_priority(level: str) -> int:
    """整合性レベルの優先度を返す（低いほど優先）"""
    priority_map = {'none': 0, 'minor': 1, 'moderate': 2, 'severe': 3, 'unknown': 4}
    return priority_map.get(level, 4)


def _commands_equal(cmd1: List[Dict[str, Any]], cmd2: List[Dict[str, Any]]) -> bool:
    """
    2つのコマンドリストが等しいかを判定。
    
    簡易比較：device と action を比較
    """
    if len(cmd1) != len(cmd2):
        return False
    
    for c1, c2 in zip(cmd1, cmd2):
        # device と action が異なれば別のコマンド
        if c1.get('device') != c2.get('device') or c1.get('action') != c2.get('action'):
            return False
    
    return True

