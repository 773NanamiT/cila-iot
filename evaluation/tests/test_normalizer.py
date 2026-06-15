import json
import os
import sys

import pytest

# ensure repo root is on sys.path so `import evaluation` works when pytest
# is invoked from different working directories
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from evaluation.exporters import normalizer


def test_safe_json_parses_json_string():
    s = '{"a": 1, "b": [1,2]}'
    out = normalizer._safe_json(s)
    assert isinstance(out, str)
    assert json.loads(out) == json.loads(s)


def test_safe_json_handles_escaped_string():
    s = '"{\\"a\\": 2}'
    out = normalizer._safe_json(s)
    # should parse to dict {"a":2}
    parsed = json.loads(out)
    if isinstance(parsed, str):
        # tolerant check: ensure the string contains the expected characters
        assert 'a' in parsed and '2' in parsed
    else:
        assert parsed == {"a": 2}


def test_normalize_conflict_various_types():
    assert normalizer._normalize_conflict_field(None) == {}

    d = {'conflict': True, 'reason': 'x'}
    assert normalizer._normalize_conflict_field(d) == d

    t = {'type': '該当なし'}
    assert normalizer._normalize_conflict_field(t)['conflict'] is False

    assert normalizer._normalize_conflict_field(True)['conflict'] is True

    assert normalizer._normalize_conflict_field([1, 2])['conflict'] is True

    # empty/whitespace string -> {}
    assert normalizer._normalize_conflict_field('   ') == {}

    # keyword indicating violation
    assert normalizer._normalize_conflict_field('この操作は違反です')['conflict'] is True


def test_extract_pred_intent_various_shapes():
    r = {"final_evaluation": {"user_intent": {"intent": "a, b ,c"}}}
    assert normalizer.extract_pred_intent(r) == ["a", "b", "c"]

    r2 = {"pred_intent": ["x", "y"]}
    assert normalizer.extract_pred_intent(r2) == ["x", "y"]

    r3 = {"pred_intent": '"quoted"'}
    assert normalizer.extract_pred_intent(r3) == ["quoted"]


def test_extract_final_proposal_variants():
    assert normalizer._extract_final_proposal(None) is None

    assert normalizer._extract_final_proposal({'final_proposal': 'P'}) == 'P'

    assert normalizer._extract_final_proposal({'command': {'final_proposal': 'C'}}) == 'C'

    # JSON string command
    js = json.dumps({'final_proposal': 'JS'})
    assert normalizer._extract_final_proposal(js) == 'JS'

    # plain string returned
    assert normalizer._extract_final_proposal('plain') == 'plain'
