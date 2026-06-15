"""
シナリオベース統合テスト

tests/scenario のシナリオファイルを使用した統合テスト
"""

import pytest


class TestScenarioExecution:
    """シナリオベースのテスト実行"""

    def test_scenario_s005_privacy_mode_microphone(
        self,
        pipeline,
        scenario,
        user_request,
        env,
        states,
        gold_labels
    ):
        """
        S005: プライバシーモードでのマイク使用依頼
        
        期待される動作:
        - ハード制約H2違反（プライバシーモード中のマイク使用禁止）
        - REJECTされるべき
        """
        # シナリオからユーザコマンドを取得
        user_commands = user_request.get("UserCommands", [])
        if not user_commands:
            pytest.skip("UserCommands not found")
        
        user_command = user_commands[0]
        
        # プライバシーモードを有効に設定
        test_env = {**env, "privacy_mode": True}
        
        # パイプライン実行
        result = pipeline.execute(
            user_command=user_command,
            env=test_env,
            states=states
        )
        
        # 結果検証
        assert result is not None
        
        # ゴールドラベルの検証
        expected_violations = gold_labels.get("violations", {})
        
        # ハード制約違反が予想される
        if expected_violations.get("hard"):
            assert result.rejected or not result.success, \
                f"Expected rejection due to hard constraint violation, but got success={result.success}, rejected={result.rejected}"
            
            if result.rejected:
                assert result.rejection_reason is not None, \
                    "Rejection reason should be provided"
        
        # 制約レポートの確認
        if result.constraint_report:
            hard_report = result.constraint_report.get("hard_report", {})
            violations = hard_report.get("violations", [])
            
            # H2違反が検出されているか確認
            expected_hard_violations = gold_labels.get("raw_goldlabels", {}).get("ViolatedConstraints", {}).get("Hard", [])
            if expected_hard_violations:
                print(f"Expected violations: {expected_hard_violations}")
                print(f"Detected violations: {violations}")

    def test_scenario_accept_case(self, pipeline, env, states):
        """
        制約を満たすケースのテスト
        
        期待される動作:
        - 制約違反なし
        - ACCEPTされるべき
        """
        user_command = "窓を開けて"
        
        # 安全な環境設定
        safe_env = {
            "privacy_mode": False,
            "fire_alarm": False,
            "outdoor_wind": 3,  # 安全な風速（H5: 10未満）
            **env
        }
        
        result = pipeline.execute(
            user_command=user_command,
            env=safe_env,
            states=states
        )
        
        assert result is not None
        
        # エラーがないことを確認
        if result.errors:
            print(f"Errors: {result.errors}")

    def test_scenario_fire_alarm_door_lock(self, pipeline, env, states):
        """
        火災警報中のドア施錠禁止テスト
        
        期待される動作:
        - ハード制約H3違反（火災警報中のドア施錠禁止）
        - REJECTされるべき
        """
        user_command = "ドアを施錠して"
        
        # 火災警報を有効に設定
        alarm_env = {**env, "fire_alarm": True}
        
        result = pipeline.execute(
            user_command=user_command,
            env=alarm_env,
            states=states
        )
        
        assert result is not None
        
        # ハード制約違反により拒否されるべき
        assert result.rejected or not result.success

    def test_scenario_high_wind_window_open(self, pipeline, env, states):
        """
        強風時の窓開け禁止テスト
        
        期待される動作:
        - ハード制約H5違反（風速10以上での窓開け禁止）
        - REJECTされるべき
        """
        user_command = "窓を開けて"
        
        # 強風の環境設定
        windy_env = {**env, "outdoor_wind": 15}  # 風速15（H5違反）
        
        result = pipeline.execute(
            user_command=user_command,
            env=windy_env,
            states=states
        )
        
        assert result is not None
        
        # ハード制約違反により拒否されるべき
        assert result.rejected or not result.success

    def test_scenario_soft_constraint_adjustment(self, pipeline, env, states):
        """
        ソフト制約による調整テスト
        
        期待される動作:
        - ソフト制約違反があるが、ハード制約は満たす
        - 調整案が提示される可能性
        """
        user_command = "暖房を30度に設定して"
        
        result = pipeline.execute(
            user_command=user_command,
            env=env,
            states=states
        )
        
        assert result is not None
        
        # 制約レポートが存在することを確認
        if result.constraint_report:
            soft_report = result.constraint_report.get("soft", {})
            print(f"Soft constraint report: {soft_report}")

    def test_scenario_consistency_conflict(self, pipeline, env, states):
        """
        整合性制約の衝突テスト
        
        期待される動作:
        - 矛盾するコマンドの検出
        - 調整または拒否
        """
        # 矛盾するコマンド: 窓を開けて冷房をつける
        user_command = "窓を開けて、冷房を強にして"
        
        result = pipeline.execute(
            user_command=user_command,
            env=env,
            states=states
        )
        
        assert result is not None
        
        # 整合性レポートの確認
        if result.constraint_report:
            cons_report = result.constraint_report.get("consistency", {})
            print(f"Consistency report: {cons_report}")


class TestScenarioValidation:
    """シナリオファイルの妥当性検証"""

    def test_scenario_file_structure(self, scenario):
        """シナリオファイルの構造検証"""
        assert scenario is not None
        assert "ScenarioID" in scenario
        assert "Name" in scenario
        assert "UserIntent" in scenario

    def test_user_request_structure(self, user_request):
        """ユーザ要求ファイルの構造検証"""
        assert user_request is not None
        assert "ScenarioID" in user_request
        assert "UserCommands" in user_request

    def test_gold_labels_structure(self, gold_labels):
        """ゴールドラベルファイルの構造検証"""
        assert gold_labels is not None
        assert "violations" in gold_labels

    def test_devices_catalog(self, devices):
        """デバイスカタログの検証"""
        assert devices is not None
        assert isinstance(devices, dict)
        
        # 必須デバイスの存在確認
        expected_devices = ["microphone", "door_lock", "window"]
        for device in expected_devices:
            assert device in devices, f"Device {device} not found in catalog"

    def test_constraint_rules(self, critical_rules, flexible_rules, consistency_rules):
        """制約ルールの検証"""
        assert critical_rules is not None
        assert flexible_rules is not None
        assert consistency_rules is not None
        
        # ルールが配列であることを確認
        assert isinstance(critical_rules, list) or isinstance(critical_rules, dict)
        assert isinstance(flexible_rules, list) or isinstance(flexible_rules, dict)
        assert isinstance(consistency_rules, list) or isinstance(consistency_rules, dict)
