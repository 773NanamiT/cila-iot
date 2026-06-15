# response_normalizer.py

def normalize_parsed_result(parsed, user_command):
    """
    LLMの解析結果を共通形式に整形する。
    変更: 単一辞書を返す従来の挙動から、複数候補を返す形式（list of dict）に変更する。

    戻り値: 候補リスト。各候補は最低限 `device`, `action`, `value`, `raw` を持つ。
    - 入力が単一の dict の場合は長さ1のリストで返す。
    - 入力が既に list の場合は各要素を正規化して返す。
    - 入力が不正な場合は1要素の "unknown" 候補を返す。
    """

    def _norm_item(item):
        if not isinstance(item, dict):
            return {
                "device": None,
                "action": None,
                "value": None,
                "raw": user_command,
            }

        item.setdefault("device", None)
        item.setdefault("action", None)
        item.setdefault("value", None)
        item["raw"] = user_command

        # Normalize common ambiguous action 'set' -> prefer 'on' when appropriate.
        # Rule: if action == 'set' (or case-insensitive) and value is None/empty,
        # treat it as an 'on' command (turning the device on).
        try:
            act = item.get("action")
            val = item.get("value")
            if isinstance(act, str) and act.strip().lower() == "set":
                sval = "" if val is None else str(val).strip().lower()

                # If the value appears to be a temperature (数字, ℃, 度, degree), keep 'set'
                import re
                if re.search(r"\d+|℃|度|°c|degree", sval):
                    # likely a temperature set operation, keep as 'set'
                    pass
                else:
                    # default: treat 'set' as 'on' (or map explicit on/off markers)
                    if sval in ("", "on", "true", "1", "start", "enable", "オン"):
                        item["action"] = "on"
                    elif sval in ("off", "false", "0", "stop", "disable", "オフ"):
                        item["action"] = "off"
                    else:
                        # no clear numeric/temperature meaning -> prefer 'on'
                        item["action"] = "on"
        except Exception:
            # keep original if any unexpected shape
            pass

        return item

    # parsed が list の場合は各要素を正規化
    if isinstance(parsed, list):
        return [_norm_item(p) for p in parsed]

    # 単一の dict の場合は1要素のリストで返却
    if isinstance(parsed, dict):
        return [_norm_item(parsed)]

    # それ以外（文字列や None 等）は不明候補を1つ返す
    return [_norm_item(None)]
