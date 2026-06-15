"""
Round 1: CommandParserAgent

コマンドをLLMでパースして中間表現に変換。
デバイスとアクションを自動抽出。
"""

import json
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

from ..blackboard import Blackboard, ParsedCmdMsg
from ...utils.normalization.device_normalizer import DeviceNormalizer
from ...prompts.command_parser import build_command_parser_prompt

try:
    from ...utils.llm_adapter import call_llm
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False


class CommandParserAgent:
    """
    戦略B: 検証ベースのハイブリッドコマンドパーサー
    
    LLMとルールベースの両方で解析し、結果を検証・統合します。
    複数デバイス、複数アクション対応。
    devices.yamlから動的にデバイスとアクションを読み込みます。
    """
    
    def _build_command_parse_prompt(self, command_text: str) -> str:
        """
        devices.yamlの定義からLLMプロンプトを動的に生成
        """
        # デバイス一覧を生成
        device_list_text = "\n".join([
            f"- {device}: {', '.join(actions)}"
            for device, actions in self.device_actions_map.items()
        ])
        
        # prompts/command_parser.pyの関数を使用
        return build_command_parser_prompt(command_text, device_list_text)

    def __init__(
        self,
        name: str = "CommandParserAgent",
        available_devices: List[str] = None,
        use_llm: bool = True,
        validation_strategy: str = "hybrid",  # hybrid, llm_only, rule_only
    ):
        self.name = name
        self.use_llm = use_llm and LLM_AVAILABLE
        self.validation_strategy = validation_strategy
        
        # devices.yamlから動的に読み込み
        self.device_normalizer = DeviceNormalizer()
        self.device_definitions = self.device_normalizer.device_definitions
        
        # devices.yamlが空の場合の警告
        if not self.device_definitions:
            print("[CommandParserAgent] WARNING: devices.yaml is empty or not found. Using fallback.")
            self.device_definitions = {}
        self._apply_device_definitions(self.device_definitions, available_devices)

    def _apply_device_definitions(
        self,
        device_definitions: Dict[str, Any],
        available_devices: List[str] = None,
    ) -> None:
        """Apply/refresh parser device schema from devices.yaml-style definitions."""
        self.device_definitions = device_definitions or {}

        if available_devices:
            self.available_devices = available_devices
        else:
            self.available_devices = list(self.device_definitions.keys()) if self.device_definitions else []

        self.device_actions_map = {}
        for device, info in self.device_definitions.items():
            if isinstance(info, dict) and "actions" in info:
                self.device_actions_map[device] = info["actions"]
            else:
                self.device_actions_map[device] = []
        self.device_alias_map = self._build_device_alias_map()

    def load_device_definitions_from_file(self, devices_yaml_path: str) -> bool:
        """Reload parser device definitions from an explicit devices.yaml path."""
        try:
            import yaml

            path = Path(devices_yaml_path)
            if not path.exists():
                return False
            with open(path, "r", encoding="utf-8") as f:
                loaded = yaml.safe_load(f) or {}
            if isinstance(loaded, dict) and "devices" in loaded and isinstance(loaded["devices"], dict):
                loaded = loaded["devices"]
            if not isinstance(loaded, dict):
                return False
            self._apply_device_definitions(loaded)
            return True
        except Exception as e:
            print(f"[CommandParserAgent] Failed to load devices.yaml from {devices_yaml_path}: {e}")
            return False

    def _build_device_alias_map(self) -> Dict[str, str]:
        """Build normalized alias -> canonical device map based on devices.yaml."""
        alias_map: Dict[str, str] = {}
        for device in self.device_actions_map.keys():
            key = self._normalize_token(device)
            if key:
                alias_map[key] = device

        manual_aliases = {
            "door": "door_lock",
            "doorlock": "door_lock",
            "lock": "door_lock",
            "mic": "microphone",
            "airconditioner": "aircon",
            "aircondition": "aircon",
            "ac": "aircon",
            "light": "lights",
        }
        for alias, target in manual_aliases.items():
            if target in self.device_actions_map and alias not in alias_map:
                alias_map[alias] = target
        return alias_map

    def _normalize_token(self, value: Any) -> str:
        if value is None:
            return ""
        text = str(value).strip().lower()
        return text.replace("-", "").replace("_", "").replace(" ", "")

    def _canonicalize_device(self, device: Any, actions: List[str]) -> str:
        """Map a parsed device token to a canonical device from devices.yaml."""
        if isinstance(device, str) and device in self.device_actions_map:
            return device

        norm = self._normalize_token(device)
        if norm in self.device_alias_map:
            return self.device_alias_map[norm]

        # Action-informed fallback: lock/unlock intent usually targets door_lock
        normalized_actions = {self._normalize_token(a) for a in actions}
        if "door_lock" in self.device_actions_map and normalized_actions & {"lock", "unlock", "close", "open"}:
            if norm in {"door", "doorlock", "lock", ""}:
                return "door_lock"

        return str(device) if isinstance(device, str) else "unknown"

    def _canonicalize_action_for_device(self, device: str, action: Any) -> str:
        """Map a parsed action token to a canonical action for the given device."""
        if device not in self.device_actions_map:
            return str(action) if action is not None else "unknown"

        available_actions = [a for a in self.device_actions_map.get(device, []) if isinstance(a, str)]
        if not available_actions:
            return str(action) if action is not None else "unknown"

        if isinstance(action, bool):
            action = "on" if action else "off"
        norm = self._normalize_token(action)

        if isinstance(action, str) and action in available_actions:
            return action
        if norm in {self._normalize_token(a) for a in available_actions}:
            for candidate in available_actions:
                if self._normalize_token(candidate) == norm:
                    return candidate

        alias_candidates = {
            "on": ["on", "enable", "start", "activate", "turnon", "true", "1"],
            "off": ["off", "disable", "stop", "deactivate", "turnoff", "false", "0"],
            "open": ["open", "opened"],
            "close": ["close", "closed"],
            "lock": ["lock", "locked", "secure"],
            "unlock": ["unlock", "unlocked"],
        }
        for canonical, aliases in alias_candidates.items():
            if norm in aliases and canonical in available_actions:
                return canonical

        # device-aware mapping: door close/open -> lock/unlock
        if device == "door_lock":
            if norm in {"close", "closed"} and "lock" in available_actions:
                return "lock"
            if norm in {"open", "opened"} and "unlock" in available_actions:
                return "unlock"

        return str(action) if action is not None else "unknown"

    def _canonicalize_device_action_map(self, device_action_map: Dict[str, Any]) -> Dict[str, List[str]]:
        """Canonicalize parser output to devices.yaml device/action keys."""
        canonical_map: Dict[str, List[str]] = {}
        if not isinstance(device_action_map, dict):
            return canonical_map

        for raw_device, raw_actions in device_action_map.items():
            if isinstance(raw_actions, list):
                actions = [a for a in raw_actions if isinstance(a, (str, bool))]
            elif raw_actions is None:
                actions = []
            else:
                actions = [raw_actions] if isinstance(raw_actions, (str, bool)) else []

            canonical_device = self._canonicalize_device(raw_device, [str(a) for a in actions])
            if canonical_device not in self.device_actions_map:
                continue

            normalized_actions: List[str] = []
            for action in actions:
                canonical_action = self._canonicalize_action_for_device(canonical_device, action)
                if canonical_action in self.device_actions_map.get(canonical_device, []):
                    normalized_actions.append(canonical_action)

            if normalized_actions:
                if canonical_device not in canonical_map:
                    canonical_map[canonical_device] = []
                canonical_map[canonical_device].extend(normalized_actions)

        return {
            device: sorted(set(actions))
            for device, actions in canonical_map.items()
            if actions
        }

    def process(
        self, blackboard: Blackboard, trace_id: str, command_text: str
    ) -> ParsedCmdMsg:
        """
        コマンドをパース（戦略B: 検証ベースハイブリッド）。
        LLMとルールベースの両方で解析し、結果を検証・統合します。

        Args:
            blackboard: Blackboard インスタンス
            trace_id: トレースID
            command_text: コマンド文字列

        Returns:
            ParsedCmdMsg
        """
        start_time = time.time()

        # ステップ1: LLMで解析（常に実行）
        llm_result = None
        validation_error = None
        retry_count = 0
        max_retries = 2
        
        if self.use_llm:
            try:
                llm_result = self._parse_with_llm(command_text)
                
                # ステップ1.5: LLM結果をバリデーション
                is_valid, validation_error = self._validate_parsed_result(llm_result)
                
                # バリデーション失敗時はリトライ
                while not is_valid and retry_count < max_retries:
                    retry_count += 1
                    print(f"[CommandParserAgent] Validation failed: {validation_error}. Retrying LLM (attempt {retry_count}/{max_retries})")
                    
                    # 修正プロンプトでLLMを再度呼び出し
                    llm_result = self._parse_with_llm_with_correction(
                        command_text, 
                        validation_error, 
                        llm_result
                    )
                    
                    # 再度バリデーション
                    is_valid, validation_error = self._validate_parsed_result(llm_result)
                
                # それでも失敗したらNoneに設定（ルール解析へフォールバック）
                if not is_valid:
                    print(f"[CommandParserAgent] LLM validation failed after {max_retries} retries. Falling back to rule-based parsing.")
                    print(f"[CommandParserAgent] Final validation error: {validation_error}")
                    llm_result = None
                else:
                    print(f"[CommandParserAgent] LLM result validated successfully")
                    
            except Exception as e:
                print(f"[CommandParserAgent] LLM parsing failed: {e}")
                llm_result = None

        # ステップ2: ルールベースで解析（常に実行）
        rule_result = self._simple_parse_multi_action(command_text)

        # ステップ3: 結果の選択
        if llm_result:
            # LLMが検証済みなら使用
            final_result = llm_result
            source = "llm_validated"
        else:
            # LLMが利用不可またはバリデーション失敗 → ルール解析を使用
            final_result = rule_result
            source = "rule_fallback"
        
        # 結果が空の場合の警告
        if not final_result.get("device_action_map") and not final_result.get("devices"):
            print(f"[CommandParserAgent] WARNING: No devices detected in command: '{command_text}'")

        # ステップ4: コマンド生成
        commands = self._build_commands(command_text, final_result)

        # ステップ5: パース情報の作成
        parsing_notes = {
            "status": f"parsed_{source}",
            "strategy": self.validation_strategy,
            "llm_result": llm_result if llm_result else None,
            "rule_result": rule_result,
            "final_result": final_result,
            "confidence": final_result.get("confidence", 0.5),
            "validation_info": {
                "validation_attempted": True,
                "retry_count": retry_count,
                "final_validation_error": validation_error if validation_error else "No error",
            },
        }

        msg = ParsedCmdMsg(
            trace_id=trace_id,
            producer=self.name,
            round=1,
            commands=commands,
            command_format="dsl",
            parsing_notes=parsing_notes,
        )

        blackboard.publish(msg)

        # トレース記録
        duration_ms = (time.time() - start_time) * 1000
        blackboard.log_agent_execution(
            self.name,
            1,
            {
                "action": "parse_commands",
                "parsing_notes": parsing_notes,
            },
            duration_ms,
        )

        return msg

    def _parse_with_llm(self, command_text: str) -> Dict[str, Any]:
        """
        LLMを使ってコマンドをパース（複数デバイス・複数アクション対応）。

        Args:
            command_text: ユーザーのコマンド

        Returns:
            {
                "device_action_map": {device: [actions...]},
                "devices": [...],
                "actions": [...],
                "confidence": 0.0-1.0,
                "primary_intent": "..."
            }
        """
        # devices.yamlベースのプロンプトを動的生成
        prompt = self._build_command_parse_prompt(command_text)

        response = ""
        try:
            response = call_llm(
                prompt=prompt,
                model="gpt-4.1-nano",
                temperature=0.3,
                max_tokens=1500,
            )

            # LLM応答から```json```ブロックを抽出
            if "```json" in response:
                json_start = response.find("```json") + len("```json")
                json_end = response.find("```", json_start)
                response = response[json_start:json_end].strip()
            elif "```" in response:
                json_start = response.find("```") + len("```")
                json_end = response.find("```", json_start)
                response = response[json_start:json_end].strip()
            
            # JSON応答を解析
            result = json.loads(response)

            # LLM応答が単デバイス形式の場合は複数デバイス形式に変換
            device_action_map = result.get("device_action_map", {})
            if not device_action_map and "device" in result and "action" in result:
                # 後方互換性：単デバイス応答を変換
                device_action_map = {
                    result.get("device", "unknown"): [result.get("action", "unknown")]
                }

            device_action_map = self._canonicalize_device_action_map(device_action_map)
            return {
                "device_action_map": device_action_map,
                "devices": result.get("devices", list(device_action_map.keys())),
                "actions": result.get("actions", []),
                "confidence": result.get("confidence", 0.5),
                "primary_intent": result.get("primary_intent", ""),
            }
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            print(f"[CommandParserAgent] Failed to parse LLM response: {e}")
            if response:
                print(f"[CommandParserAgent] Full response:\n{response}")
            return {
                "device_action_map": {},
                "devices": [],
                "actions": [],
                "confidence": 0.0,
                "primary_intent": "",
            }

    def _simple_parse_multi_action(self, command_text: str) -> Dict[str, Any]:
        """
        複数アクション対応の簡易パース（devices.yamlベース）。
        1つのデバイスに複数のアクションが含まれる場合も検出します。

        例: 「カメラをオンにしてズームを最大に」
        → {"camera": ["on", "zoom_max"]}
        """
        # devices.yamlからデバイスキーワードを動的に生成
        device_keywords = {}
        for device_name in self.device_definitions.keys():
            # デバイス名をキーワードとして使用（英語名と日本語名の対応は簡易的）
            keywords = [device_name]
            
            # 一般的な日本語の別名マッピング
            japanese_aliases = {
                "camera": ["カメラ", "camera", "映像", "監視"],
                "microphone": ["マイク", "microphone", "音声", "録音"],
                "door": ["ドア", "door", "施錠"],
                "window": ["窓", "window", "カーテン"],
                "light": ["照明", "ライト", "light", "電気", "あかり"],
                "lights": ["照明", "ライト", "lights", "電気", "あかり"],
                "dehumidifier": ["除湿", "除湿機", "dehumidifier"],
                "humidifier": ["加湿", "加湿機", "humidifier"],
                "air_purifier": ["空気清浄", "purifier", "清浄機"],
                "heater": ["ヒーター", "暖房", "heater", "暖かく"],
                "aircon": ["エアコン", "aircon", "air_conditioner", "冷暖房"],
                "air_conditioner": ["エアコン", "air_conditioner", "冷暖房"],
                "blind": ["ブラインド", "blind", "日よけ"],
                "speaker": ["スピーカー", "speaker", "音響"],
                "sprinkler": ["スプリンクラー", "sprinkler", "散水"],
                "robot_vacuum": ["ロボット掃除機", "掃除機", "robot_vacuum"],
            }
            
            if device_name in japanese_aliases:
                keywords.extend(japanese_aliases[device_name])
            
            device_keywords[device_name] = keywords
        
        # アクションキーワードマッピング（devices.yamlのアクションに対応）
        action_keywords = {}
        all_actions = set()
        for actions in self.device_actions_map.values():
            if isinstance(actions, list):
                all_actions.update(actions)
        
        # アクションごとの日本語キーワード
        action_japanese_map = {
            "on": ["つけ", "オン", "on", "起動", "開始", "入れ"],
            "off": ["消", "切", "オフ", "off", "終了", "停止"],
            "open": ["開け", "あけ", "オープン", "open"],
            "close": ["閉", "閉じ", "クローズ", "close"],
            "lock": ["ロック", "施錠", "lock"],
            "unlock": ["アンロック", "開錠", "unlock"],
            "cool_on": ["冷房", "クール", "cool", "冷やす"],
            "heat_on": ["暖房", "ヒート", "heat", "温める"],
        }
        
        for action in all_actions:
            if isinstance(action, str):  # アクションが文字列であることを確認
                if action in action_japanese_map:
                    action_keywords[action] = action_japanese_map[action]
                else:
                    # デフォルト：英語名をそのまま使用
                    action_keywords[action] = [action, action.replace("_", " ")]
        
        # デバイス×アクションのマッピング
        device_action_map = {}
        
        # 各デバイスキーワードを検索
        for device_name, keywords in device_keywords.items():
            # キーワードが文字列のリストであることを確認
            valid_keywords = [k for k in keywords if isinstance(k, str)]
            if any(word in command_text for word in valid_keywords):
                # このデバイスに対するすべてのアクションを検出
                actions = []
                available_actions = self.device_actions_map.get(device_name, [])
                
                for action in available_actions:
                    if not isinstance(action, str):
                        continue  # アクションが文字列でない場合はスキップ
                    
                    action_kws = action_keywords.get(action, [action])
                    # キーワードが文字列のリストであることを確認
                    valid_action_kws = [k for k in action_kws if isinstance(k, str)]
                    if any(word in command_text for word in valid_action_kws):
                        actions.append(action)
                
                if actions:
                    device_action_map[device_name] = actions
        
        # デバイスが見つからない場合
        if not device_action_map:
            return {
                "device_action_map": {},
                "devices": [],
                "actions": [],
                "confidence": 0.0,
            }
        
        device_action_map = self._canonicalize_device_action_map(device_action_map)
        return {
            "device_action_map": device_action_map,
            "devices": list(device_action_map.keys()),
            "actions": list(set(action for actions in device_action_map.values() for action in actions)),
            "confidence": 0.7,  # ルールベースの信頼度
        }

    def _validate_and_merge(self, llm_result: Dict, rule_result: Dict) -> tuple:
        """
        LLMとルールベースの結果を検証・統合（戦略B）。
        
        Returns:
            (merged_result, source)
        """
        llm_devices = set(llm_result.get("devices", []))
        rule_devices = set(rule_result.get("devices", []))
        
        # デバイスの一致度を計算
        common_devices = llm_devices & rule_devices
        match_score = len(common_devices) / max(len(llm_devices | rule_devices), 1)
        
        # 高い一致度 → LLM結果を使用（検証済み）
        if match_score >= 0.7 and llm_result.get("confidence", 0) >= 0.7:
            return llm_result, "llm_validated"
        
        # 中程度の一致度 → マージして使用
        elif match_score >= 0.4:
            merged = self._merge_results(llm_result, rule_result)
            return merged, "merged"
        
        # 低い一致度 → ルール結果を使用（LLMが不安定）
        else:
            return rule_result, "rule_fallback"

    def _merge_results(self, llm_result: Dict, rule_result: Dict) -> Dict:
        """
        LLMとルール結果をマージ。
        両者の強みを統合します。
        """
        llm_map = llm_result.get("device_action_map", {})
        rule_map = rule_result.get("device_action_map", {})
        
        merged_map = {}
        
        # ルール結果から開始（信頼性が高い）
        merged_map.update(rule_map)
        
        # LLM結果で上書き（複数アクション検出能力を活用）
        for device, actions in llm_map.items():
            if device in merged_map:
                # 両方に存在 → マージ
                merged_map[device] = list(set(merged_map[device] + actions))
            else:
                # ルールに無いデバイス → LLMの結果を追加
                merged_map[device] = actions
        
        merged_map = self._canonicalize_device_action_map(merged_map)
        return {
            "device_action_map": merged_map,
            "devices": list(merged_map.keys()),
            "actions": list(set(action for actions in merged_map.values() for action in actions)),
            "confidence": 0.75,  # マージ結果の信頼度
        }

    def _validate_parsed_result(self, result: Dict[str, Any]) -> Tuple[bool, str]:
        """
        LLMが返した解析結果をバリデーション。
        デバイスとアクションがdevices.yamlに定義されているか確認。
        
        Returns:
            (is_valid, error_message)
            - is_valid: True if all devices/actions are valid
            - error_message: Description of validation errors (empty if valid)
        """
        if not result:
            return False, "Result is None or empty"
        
        device_action_map = result.get("device_action_map", {})
        
        if not device_action_map:
            return False, "No device_action_map found in result"
        
        invalid_devices = []
        invalid_actions = {}  # device -> list of invalid actions
        
        for device, actions in device_action_map.items():
            # デバイスが定義されているか確認
            if device not in self.device_definitions:
                invalid_devices.append(device)
                continue
            
            # そのデバイスの有効なアクションを取得
            valid_actions = self.device_definitions[device].get("actions", [])
            
            # アクションが有効か確認
            for action in actions:
                if action not in valid_actions:
                    if device not in invalid_actions:
                        invalid_actions[device] = []
                    invalid_actions[device].append(action)
        
        # バリデーション結果
        if invalid_devices or invalid_actions:
            error_details = []
            if invalid_devices:
                error_details.append(f"Undefined devices: {invalid_devices}")
            if invalid_actions:
                for device, actions in invalid_actions.items():
                    error_details.append(f"Device '{device}': invalid actions {actions}")
            
            error_message = "; ".join(error_details)
            return False, error_message
        
        return True, ""

    def _parse_with_llm_with_correction(
        self, 
        command_text: str, 
        validation_error: str,
        previous_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        バリデーション失敗時に、修正プロンプトでLLMを再度呼び出す。
        LLMに何が間違っていたかを伝えて、修正を促す。
        """
        # 利用可能なデバイス・アクションのリストを作成
        valid_devices_info = "\n".join([
            f"- {device}: {', '.join(info.get('actions', []))}"
            for device, info in self.device_definitions.items()
        ])
        
        # 修正プロンプトを作成
        correction_prompt = f"""前回の解析に以下の問題がありました：
        
問題: {validation_error}

不正な解析結果: {previous_result.get('device_action_map', {})}

利用可能なデバイスとアクション：
{valid_devices_info}

上記の利用可能なデバイスとアクションのみを使用して、以下のユーザーコマンドを正しく解析してください：

ユーザーコマンド: {command_text}

以下のJSON形式で応答してください：
{{
    "device_action_map": {{"デバイス名": ["アクション1", "アクション2"]}},
    "confidence": 0.8
}}

必ず利用可能なデバイスとアクションのみを使用し、不明な場合は空の"device_action_map"を返してください。"""
        
        try:
            from cila.llm_interface import call_llm
            response = call_llm(
                prompt=correction_prompt,
                model=self.llm_model,
                temperature=0.3,
                max_tokens=1500
            )
            
            # JSON抽出
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if not json_match:
                print("[CommandParserAgent] No JSON found in LLM correction response")
                return {"device_action_map": {}, "confidence": 0.0}
            
            result = json.loads(json_match.group())
            device_action_map = result.get("device_action_map", {})
            
            device_action_map = self._canonicalize_device_action_map(device_action_map)
            return {
                "device_action_map": device_action_map,
                "devices": list(device_action_map.keys()),
                "actions": [action for actions in device_action_map.values() for action in actions],
                "confidence": result.get("confidence", 0.5),
                "primary_intent": result.get("primary_intent", ""),
            }
        except Exception as e:
            print(f"[CommandParserAgent] LLM correction failed: {e}")
            return {"device_action_map": {}, "confidence": 0.0}

    def _build_commands(self, command_text: str, result: Dict) -> List[Dict]:
        """
        解析結果からコマンドリストを生成。
        複数デバイス×複数アクションに対応。
        """
        commands = []
        device_action_map = self._canonicalize_device_action_map(result.get("device_action_map", {}))
        
        if not device_action_map:
            # フォールバック：単一デバイス
            device = self._canonicalize_device(result.get("device", "unknown"), [str(result.get("action", "unknown"))])
            action = self._canonicalize_action_for_device(device, result.get("action", "unknown"))
            commands.append({
                "text": command_text,
                "type": "raw",
                "device": device,
                "action": action,
            })
        else:
            # デバイス×アクション のすべての組み合わせ
            for device, actions in device_action_map.items():
                for action in actions:
                    commands.append({
                        "text": command_text,
                        "type": "raw",
                        "device": device,
                        "action": action,
                    })
        
        return commands
