# general_response_parser.py
import json
import re


def _validate_resolution_proposal(proposal: dict) -> tuple[bool, str]:
    """
    Resolution提案の個別プロポーザルをバリデーション
    
    Args:
        proposal: 提案オブジェクト
        
    Returns:
        (is_valid, error_message)
    """
    required_fields = ["proposal_id", "title", "description", "commands", "rationale"]
    for field in required_fields:
        if field not in proposal:
            return False, f"Missing required field: '{field}'"
    
    commands = proposal.get("commands", [])
    if not isinstance(commands, list):
        return False, "'commands' must be a list"
    
    for i, cmd in enumerate(commands):
        if not isinstance(cmd, dict):
            return False, f"Command {i} must be a dictionary"
        if "device" not in cmd or "action" not in cmd:
            return False, f"Command {i} missing 'device' or 'action'"
    
    if "estimated_soft_score" in proposal:
        score = proposal["estimated_soft_score"]
        if not isinstance(score, (int, float)) or not (0.0 <= score <= 1.0):
            return False, f"'estimated_soft_score' must be in range [0.0, 1.0], got {score}"
    
    if "estimated_hard_satisfaction" in proposal:
        if not isinstance(proposal["estimated_hard_satisfaction"], bool):
            return False, "'estimated_hard_satisfaction' must be boolean"
    
    return True, ""


def _normalize_incomplete_proposal(incomplete: dict, proposal_id: int = 1) -> dict:
    """
    不完全なJSON提案（例: {\"proposal\": \"...\"}）を補完
    
    Args:
        incomplete: 不完全な提案オブジェクト
        proposal_id: 提案ID
        
    Returns:
        補完された提案辞書
    """
    # 提案内容を抽出（複数の可能なキー名に対応）
    content = None
    for key in ["proposal", "提案", "suggestion", "description", "title"]:
        if key in incomplete and incomplete[key]:
            content = incomplete[key]
            break
    
    if not content:
        content = "提案内容が不明確です"
    
    # 簡単な解析：最初の文を title に
    sentences = content.split("。")
    title = sentences[0].replace("\n", "").strip()[:60]
    if not title or len(title) < 5:
        title = "LLMからの提案"
    
    # JSON提案オブジェクトを構築（内容をrationale に直接格納）
    proposal = {
        "proposal_id": incomplete.get("proposal_id", proposal_id),
        "title": title,
        "description": content,
        "commands": incomplete.get("commands", []),
        "rationale": content,  # 提案内容をそのまま rationale に格納
        "estimated_hard_satisfaction": incomplete.get("estimated_hard_satisfaction", False),
        "estimated_soft_score": incomplete.get("estimated_soft_score", 0.5),
        "estimated_consistency_level": incomplete.get("estimated_consistency_level", "consistent"),
        "expected_effects": incomplete.get("expected_effects", {
            "user_intent_alignment": "提案の詳細を確認してください",
            "constraint_compliance": "制約との適合性を確認してください",
            "side_effects": "LLM提案から抽出"
        })
    }
    return proposal


def _convert_text_to_json_proposal(text: str, proposal_id: int = 1) -> dict:
    """
    テキスト形式の提案をJSON形式に変換
    
    Args:
        text: テキスト形式の提案
        proposal_id: 提案ID
        
    Returns:
        JSON形式の提案辞書
    """
    # テキストから提案内容を抽出
    # "提案: ..." の形式から内容を取得
    if "提案:" in text:
        content = text.split("提案:")[1].strip()
    else:
        content = text.strip()
    
    # 簡単な解析：最初の文を title に、全体を description に
    sentences = content.split("。")
    title = sentences[0].replace("\n", "").strip()[:60]
    if not title:
        title = "LLMからの提案"
    
    # JSON提案オブジェクトを構築（テキスト内容をrationale に直接格納）
    proposal = {
        "proposal_id": proposal_id,
        "title": title,
        "description": content,
        "commands": [],  # テキストからコマンドを抽出できない場合は空
        "rationale": content,  # テキスト内容をそのまま rationale に格納
        "estimated_hard_satisfaction": False,  # 保守的に False
        "estimated_soft_score": 0.5,
        "estimated_consistency_level": "consistent",
        "expected_effects": {
            "user_intent_alignment": "提案の詳細を確認してください",
            "constraint_compliance": "制約との適合性を確認してください",
            "side_effects": "テキスト提案から自動抽出"
        }
    }
    return proposal


def parse_general_resolution_reply(reply: str):
    """
    LLMから返ってきた応答をパースし、バリデーションを適用する。
    JSON形式・テキスト形式の両方をサポート。
    """
    
    print(f"\n[ResolutionParser] Parsing LLM reply (length: {len(reply)} chars)")
    print(f"[ResolutionParser] Full reply:\n{reply}")
    
    # まずJSON配列形式を試みる（最も期待される形式）
    array_match = re.search(r'\[\s*\{.*\}\s*\]', reply, re.DOTALL)
    if array_match:
        try:
            result = json.loads(array_match.group())
            if isinstance(result, list):
                print(f"[ResolutionParser] Detected JSON array format with {len(result)} proposals")
                validated_proposals = []
                for proposal in result:
                    is_valid, error_msg = _validate_resolution_proposal(proposal)
                    if is_valid:
                        validated_proposals.append(proposal)
                    else:
                        print(f"[ResolutionParser] Proposal validation failed: {error_msg}")
                        print(f"[ResolutionParser] Skipping invalid proposal: {proposal.get('title', 'Unknown')}")
                
                if validated_proposals:
                    print(f"[ResolutionParser] Returning {len(validated_proposals)} validated proposals")
                    return {
                        "conflict": True,
                        "resolution": json.dumps(validated_proposals, ensure_ascii=False, indent=2),
                        "suggestion": f"{len(validated_proposals)}個の提案を生成しました",
                        "alternatives": validated_proposals
                    }
                else:
                    print(f"[ResolutionParser] No valid proposals after validation")
        except json.JSONDecodeError as e:
            print(f"[ResolutionParser] JSON array parse failed: {e}")
            pass
    
    # 次にJSON単一オブジェクト形式を試みる
    json_match = re.search(r'\{.*\}', reply, re.DOTALL)
    if json_match:
        try:
            result = json.loads(json_match.group())
            
            if isinstance(result, dict):
                print(f"[ResolutionParser] Detected single object format")
                is_valid, error_msg = _validate_resolution_proposal(result)
                if is_valid:
                    print(f"[ResolutionParser] Single proposal validated successfully")
                    return {
                        "conflict": True,
                        "resolution": json.dumps(result, ensure_ascii=False, indent=2),
                        "suggestion": result.get("title", "提案"),
                        "alternatives": [result]
                    }
                else:
                    # バリデーション失敗時は不完全な提案を正規化
                    print(f"[ResolutionParser] Validation failed: {error_msg} - attempting to normalize incomplete proposal")
                    normalized = _normalize_incomplete_proposal(result, proposal_id=1)
                    print(f"[ResolutionParser] Normalized incomplete proposal: {normalized.get('title', 'Unknown')}")
                    return {
                        "conflict": True,
                        "resolution": json.dumps(normalized, ensure_ascii=False, indent=2),
                        "suggestion": normalized.get("title", "提案"),
                        "alternatives": [normalized]
                    }
        
        except json.JSONDecodeError as e:
            print(f"[ResolutionParser] JSON object parse failed: {e}")
            pass
    else:
        print(f"[ResolutionParser] No JSON pattern found in reply")
    
    # テキスト形式の提案を検出
    safe_keywords = ["問題ありません", "問題ない", "矛盾しません", "制約違反はありません"]
    if any(kw in reply for kw in safe_keywords):
        print(f"[ResolutionParser] Detected safe keyword - no conflict")
        return {
            "conflict": False, 
            "resolution": "",
            "suggestion": "",
            "alternatives": []
        }
    
    # テキスト形式の提案を JSON に変換
    if "提案:" in reply or len(reply) > 30:
        print(f"[ResolutionParser] Detected text format proposal - converting to JSON")
        try:
            # テキストを複数の提案に分割（改行や句点で分割）
            proposals_text = []
            if "提案:" in reply:
                # 複数の「提案:」があるかチェック
                parts = reply.split("提案:")
                proposals_text = [p.strip() for p in parts[1:] if p.strip()]
            else:
                proposals_text = [reply]
            
            converted_proposals = []
            for i, proposal_text in enumerate(proposals_text[:3], 1):  # 最大3個まで
                converted = _convert_text_to_json_proposal(proposal_text, proposal_id=i)
                converted_proposals.append(converted)
            
            if converted_proposals:
                print(f"[ResolutionParser] Converted {len(converted_proposals)} text proposals to JSON")
                return {
                    "conflict": True,
                    "resolution": json.dumps(converted_proposals, ensure_ascii=False, indent=2),
                    "suggestion": f"{len(converted_proposals)}個のテキスト提案をJSON変換しました",
                    "alternatives": converted_proposals
                }
        except Exception as e:
            print(f"[ResolutionParser] Text conversion failed: {e}")
    
    print(f"[ResolutionParser] Using legacy text format - alternatives will be empty!")
    return {
        "conflict": True, 
        "resolution": reply,
        "suggestion": reply,
        "alternatives": []
    }
