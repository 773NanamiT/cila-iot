"""Tests for the soft constraint tool and the agent tool-calling path."""

import uuid

from src.cila.agent.blackboard import Blackboard
from src.cila.agent.blackboard.messages import (
    ContextMsg,
    IntentMsg,
    NormalizedReqMsg,
    ParsedCmdMsg,
    TaskSpecMsg,
)
from src.cila.agent.constraint_reasoning.soft_constraint_agent import SoftConstraintAgent
from src.cila.constraints.soft import evaluate_soft_constraints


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


def test_soft_constraint_tool_detects_rule_violation():
    result = evaluate_soft_constraints(
        device="heater",
        action="on",
        context={"temperature_c": 30},
        rules=[
            {
                "id": "S1",
                "device": "heater",
                "action": "on",
                "reason": "High temperature makes heater unnecessary",
            }
        ],
    )

    assert result["violated"] is True
    assert result["is_satisfied"] is False
    assert result["violations"]
    assert result["violations"][0]["rule_id"] == "S1"


def test_soft_constraint_agent_uses_tool_result(monkeypatch):
    agent = SoftConstraintAgent()
    agent.set_soft_rules([
        {
            "id": "S1",
            "device": "heater",
            "action": "on",
            "reason": "High temperature makes heater unnecessary",
        }
    ])

    stub_result = {
        "violated": True,
        "is_satisfied": False,
        "reason": "stubbed tool result",
        "violations": [{"type": "soft", "rule_id": "stub", "description": "stubbed tool result"}],
        "improvement_opportunities": [{"type": "soft", "rule_id": "stub", "description": "stubbed tool result"}],
        "debug_info": {"candidate_rules": []},
        "evaluation_source": "tool_stub",
    }

    monkeypatch.setattr(agent, "_should_use_llm_tool", lambda: True)
    monkeypatch.setattr(agent, "_invoke_llm_tool", lambda device, action, context: stub_result)

    blackboard = Blackboard(trace_id="trace-soft-tool")
    task_spec = _build_task_spec("heater", "on", {"temperature_c": 30})

    report = agent.evaluate(blackboard, "trace-soft-tool", task_spec)

    assert report.is_satisfied is False
    assert report.violations[0]["rule_id"] == "stub"
    assert blackboard.read("SoftReportMsg", "trace-soft-tool") is not None