"""Tests for the hard constraint tool and the agent tool-calling path."""

import uuid

from src.cila.agent.blackboard import Blackboard
from src.cila.agent.blackboard.messages import (
    ContextMsg,
    IntentMsg,
    NormalizedReqMsg,
    ParsedCmdMsg,
    TaskSpecMsg,
)
from src.cila.agent.constraint_reasoning.hard_constraint_agent import HardConstraintAgent
from src.cila.constraints.hard import evaluate_hard_constraints


def _build_task_spec(device: str, action: str, environment_state: dict) -> TaskSpecMsg:
    trace_id = str(uuid.uuid4())
    normalized_request = NormalizedReqMsg(
        trace_id=trace_id,
        producer="test",
        round=1,
        normalized_text=f"{device} {action}",
    )
    parsed_commands = ParsedCmdMsg(
        trace_id=trace_id,
        producer="test",
        round=1,
        commands=[{"device": device, "action": action, "text": f"{device} {action}"}],
        command_format="json",
    )
    intent = IntentMsg(
        trace_id=trace_id,
        producer="test",
        round=1,
        primary_goal="test",
    )
    context = ContextMsg(
        trace_id=trace_id,
        producer="test",
        round=1,
        device_list={},
        environment_state=environment_state,
        device_states={},
        user_permissions=[],
        constraints={},
    )
    return TaskSpecMsg(
        trace_id=trace_id,
        producer="test",
        round=1,
        normalized_request=normalized_request,
        parsed_commands=parsed_commands,
        intent=intent,
        context=context,
    )


def test_hard_constraint_tool_detects_rule_violation():
    result = evaluate_hard_constraints(
        device="microphone",
        action="on",
        context={"privacy_mode": True},
        rules=[
            {
                "id": "H2",
                "device": "microphone",
                "action": "on",
                "reason": "Privacy mode prohibits microphone usage",
            }
        ],
    )

    assert result["conflict"] is True
    assert result["is_feasible"] is False
    assert result["violations"]
    assert result["violations"][0]["rule"] == "H2"


def test_hard_constraint_agent_uses_tool_result(monkeypatch):
    agent = HardConstraintAgent()
    agent.set_hard_rules([
        {
            "id": "H2",
            "device": "microphone",
            "action": "on",
            "reason": "Privacy mode prohibits microphone usage",
        }
    ])

    stub_result = {
        "conflict": True,
        "is_feasible": False,
        "reason": "stubbed tool result",
        "matched_rule": {"device": "microphone", "action": "on"},
        "matched_conditions": [],
        "violations": [{"type": "hard", "rule": "stub", "description": "stubbed tool result"}],
        "severity_scores": {"stub": 1.0},
        "debug_info": {"candidate_rules": []},
        "evaluation_source": "tool_stub",
    }

    monkeypatch.setattr(agent, "_should_use_llm_tool", lambda: True)
    monkeypatch.setattr(agent, "_invoke_llm_tool", lambda device, action, context: stub_result)

    blackboard = Blackboard(trace_id="trace-hard-tool")
    task_spec = _build_task_spec("microphone", "on", {"privacy_mode": True})

    report = agent.evaluate(blackboard, "trace-hard-tool", task_spec)

    assert report.is_feasible is False
    assert report.violations[0]["rule"] == "stub"
    assert blackboard.read("HardReportMsg", "trace-hard-tool") is not None