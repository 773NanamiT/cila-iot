from __future__ import annotations

from pathlib import Path
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap, CommentedSeq
from ruamel.yaml.scalarstring import DoubleQuotedScalarString as DQ


yaml = YAML()
yaml.preserve_quotes = True
yaml.indent(mapping=2, sequence=4, offset=2)


KEYS_FORCE_QUOTE = {"Name", "Description", "UserIntent", "name", "type", "description"}
KEYS_FORCE_QUOTE_REASON = {"reason", "recommendation", "reason_ja"}
KEY_LIST_FORCE_QUOTE = {"UserCommands", "ConsistencyViolationReasons", "examples"}


def _unwrap_quotes(s: str) -> str:
    if not isinstance(s, str):
        return s
    cur = s.strip()
    # remove one layer of matching quotes repeatedly (up to 2 layers)
    for _ in range(2):
        if len(cur) >= 2 and ((cur[0] == cur[-1]) and cur[0] in ('"', "'")):
            inner = cur[1:-1]
            # avoid stripping when inner contains the same quote char unescaped
            q = cur[0]
            if q not in inner:
                cur = inner
            else:
                break
        else:
            break
    return cur


def _to_plain(v: Any) -> Any:
    # Convert ruamel scalar types to plain Python types (drop styles)
    if isinstance(v, (str, int, float, bool)) or v is None:
        return v
    try:
        return str(v) if not isinstance(v, (dict, list)) else v
    except Exception:
        return v


def _normalize_node(node: Any) -> Any:
    # Mapping
    if isinstance(node, CommentedMap):
        out = CommentedMap()
        for k, v in node.items():
            key = str(k)
            if key in KEYS_FORCE_QUOTE:
                sv = _unwrap_quotes(str(v) if not isinstance(v, CommentedSeq) else "")
                out[key] = DQ(sv)
            elif key in KEYS_FORCE_QUOTE_REASON and isinstance(v, str):
                sv = _unwrap_quotes(str(v))
                out[key] = DQ(sv)
            elif key in KEY_LIST_FORCE_QUOTE and isinstance(v, (list, CommentedSeq)):
                arr = CommentedSeq()
                for item in v:
                    sv = _unwrap_quotes(str(item))
                    arr.append(DQ(sv))
                out[key] = arr
            else:
                out[key] = _normalize_node(v)
        return out
    # Sequence
    if isinstance(node, CommentedSeq):
        out = CommentedSeq()
        for item in node:
            out.append(_normalize_node(item))
        return out
    # Scalar
    if isinstance(node, str):
        return _unwrap_quotes(node)
    return _to_plain(node)


def _process_file(path: Path) -> bool:
    data = None
    with path.open("r", encoding="utf-8") as f:
        data = yaml.load(f)
    if data is None:
        return False
    new_data = _normalize_node(data)
    with path.open("w", encoding="utf-8") as f:
        yaml.dump(new_data, f)
    return True


def normalize_yaml_quotes(root: str | Path = "evaluation/datasets/auto_scenarios_sets") -> int:
    """Normalize YAML quotes under the given root directory.
    - Remove redundant quotes from all scalars
    - Force double quotes for Name/Description/UserIntent/UserCommands items
    Returns number of files updated.
    """
    base = Path(root)
    if not base.exists():
        return 0
    count = 0
    for p in base.rglob("*.yaml"):
        try:
            if _process_file(p):
                count += 1
        except Exception:
            # Leave problematic files untouched
            pass
    return count
