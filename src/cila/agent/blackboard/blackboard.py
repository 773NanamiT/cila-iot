"""
Blackboard / Message Bus implementation.

マルチエージェント間の疎結合な協調を実現する共有ワークスペース。
"""

from typing import Any, Dict, List, Optional, Type, TypeVar, Generic
from datetime import datetime
from collections import defaultdict
import threading
from .messages import BaseMessage, TraceLog, TraceLogEntry

T = TypeVar('T', bound=BaseMessage)


class Blackboard:
    """
    Blackboard パターンの実装。
    - メッセージの保存・検索
    - 購読・発行（pub/sub）
    - トレース・ログ管理
    - スレッドセーフな操作
    """

    def __init__(self, trace_id: str):
        self.trace_id = trace_id
        self._lock = threading.RLock()

        # メッセージストア：{message_type: {trace_id: latest_message}}
        self._messages: Dict[str, Dict[str, BaseMessage]] = defaultdict(dict)

        # メッセージ履歴：{trace_id: [messages]}
        self._history: Dict[str, List[BaseMessage]] = defaultdict(list)

        # 購読者リスト：{message_type: [callbacks]}
        self._subscribers: Dict[str, List[callable]] = defaultdict(list)

        # トレースログ
        self._trace_log = TraceLog(
            trace_id=trace_id,
            started_at=datetime.now()
        )

    # ========================================================================
    # メッセージ操作（Publish / Read）
    # ========================================================================

    def publish(self, message: BaseMessage) -> None:
        """
        メッセージを Blackboard に発行（書き込み）。

        Args:
            message: 発行するメッセージ

        Effects:
            - メッセージストアに保存
            - 履歴に追加
            - 購読者に通知
            - トレースログに記録
        """
        with self._lock:
            message_type = message.__class__.__name__

            # メッセージストアに保存
            self._messages[message_type][message.trace_id] = message

            # 履歴に追加
            self._history[message.trace_id].append(message)

            # トレースログに記録
            self._log_event(
                event_type='message_published',
                details={
                    'message_type': message_type,
                    'producer': message.producer,
                    'round': message.round,
                    'confidence': message.confidence
                }
            )

            # 購読者に通知
            if message_type in self._subscribers:
                for callback in self._subscribers[message_type]:
                    try:
                        callback(message)
                    except Exception as e:
                        self._log_event(
                            event_type='subscriber_error',
                            details={'error': str(e), 'callback': callback.__name__}
                        )

    def read(self, message_type: str, trace_id: Optional[str] = None) -> Optional[BaseMessage]:
        """
        メッセージストアから最新メッセージを読み取る。

        Args:
            message_type: メッセージの型名（例：'TaskSpecMsg'）
            trace_id: 特定のtrace_idのメッセージを取得。省略時は現在のtrace_id

        Returns:
            メッセージ、またはなければ None
        """
        with self._lock:
            if trace_id is None:
                trace_id = self.trace_id

            return self._messages.get(message_type, {}).get(trace_id)

    def read_all(self, message_type: str) -> List[BaseMessage]:
        """
        指定型のすべてのメッセージを取得。

        Args:
            message_type: メッセージの型名

        Returns:
            メッセージのリスト
        """
        with self._lock:
            return list(self._messages.get(message_type, {}).values())

    def read_history(self, trace_id: Optional[str] = None) -> List[BaseMessage]:
        """
        実行履歴を取得。

        Args:
            trace_id: 特定のtrace_idの履歴。省略時は現在のtrace_id

        Returns:
            メッセージ履歴
        """
        with self._lock:
            if trace_id is None:
                trace_id = self.trace_id
            return list(self._history.get(trace_id, []))

    # ========================================================================
    # 購読（Subscribe）
    # ========================================================================

    def subscribe(self, message_type: str, callback: callable) -> None:
        """
        メッセージ型に対する購読を登録。

        Args:
            message_type: 購読するメッセージ型
            callback: メッセージ発行時に呼ばれるコールバック（message を受け取る）
        """
        with self._lock:
            self._subscribers[message_type].append(callback)

    def unsubscribe(self, message_type: str, callback: callable) -> None:
        """購読を解除。"""
        with self._lock:
            if message_type in self._subscribers:
                try:
                    self._subscribers[message_type].remove(callback)
                except ValueError:
                    pass

    # ========================================================================
    # トレース・ログ管理
    # ========================================================================

    def _log_event(self, event_type: str, details: Dict[str, Any], duration_ms: Optional[float] = None) -> None:
        """内部的なトレース記録。"""
        entry = TraceLogEntry(
            trace_id=self.trace_id,
            producer='blackboard',
            round=0,  # Blackboard 自身は round 番号を持たない
            event_type=event_type,
            details=details,
            duration_ms=duration_ms
        )
        self._trace_log.entries.append(entry)

    def log_agent_execution(self, agent_name: str, round_num: int, details: Dict[str, Any], duration_ms: float) -> None:
        """
        エージェント実行をトレースログに記録。

        Args:
            agent_name: エージェント名
            round_num: ラウンド番号
            details: 実行の詳細
            duration_ms: 実行時間（ミリ秒）
        """
        with self._lock:
            entry = TraceLogEntry(
                trace_id=self.trace_id,
                producer=agent_name,
                round=round_num,
                event_type='agent_execution',
                details=details,
                duration_ms=duration_ms
            )
            self._trace_log.entries.append(entry)

    def get_trace_log(self) -> TraceLog:
        """完全なトレースログを取得。"""
        with self._lock:
            log_copy = TraceLog(
                trace_id=self._trace_log.trace_id,
                entries=list(self._trace_log.entries),
                started_at=self._trace_log.started_at,
                completed_at=self._trace_log.completed_at
            )
            return log_copy

    def finalize_trace_log(self) -> None:
        """トレースログを最終化（完了時刻を記録）。"""
        with self._lock:
            self._trace_log.completed_at = datetime.now()

    # ========================================================================
    # 便利なヘルパーメソッド
    # ========================================================================

    def get_latest_by_round(self, message_type: str, round_num: int) -> Optional[BaseMessage]:
        """
        特定ラウンドの最新メッセージを取得。

        Args:
            message_type: メッセージ型
            round_num: ラウンド番号

        Returns:
            メッセージ、またはなければ None
        """
        with self._lock:
            messages = self._messages.get(message_type, {}).values()
            round_messages = [m for m in messages if m.round == round_num]
            if round_messages:
                return max(round_messages, key=lambda m: m.timestamp)
            return None

    def get_messages_by_producer(self, producer: str) -> List[BaseMessage]:
        """
        特定プロデューサーがすべて発行したメッセージを取得。

        Args:
            producer: プロデューサー名

        Returns:
            メッセージリスト
        """
        with self._lock:
            result = []
            for messages_dict in self._messages.values():
                for msg in messages_dict.values():
                    if msg.producer == producer:
                        result.append(msg)
            return result

    def clear(self) -> None:
        """Blackboard をクリア（テスト用）。"""
        with self._lock:
            self._messages.clear()
            self._history.clear()
            self._subscribers.clear()
            self._trace_log = TraceLog(
                trace_id=self.trace_id,
                started_at=datetime.now()
            )

    def snapshot(self) -> Dict[str, Any]:
        """
        現在の状態をスナップショットとして取得（デバッグ用）。

        Returns:
            {message_type: latest_message_dict, ...}
        """
        with self._lock:
            snapshot = {}
            for msg_type, msgs_dict in self._messages.items():
                for trace_id, msg in msgs_dict.items():
                    key = f"{msg_type}[{trace_id}]"
                    snapshot[key] = msg.dict()
            return snapshot

    def get_stats(self) -> Dict[str, Any]:
        """Blackboard の統計情報を取得。"""
        with self._lock:
            total_messages = sum(len(d) for d in self._messages.values())
            total_history = sum(len(h) for h in self._history.values())
            return {
                'total_message_types': len(self._messages),
                'total_messages': total_messages,
                'total_history_entries': total_history,
                'subscriber_count': sum(len(subs) for subs in self._subscribers.values()),
                'trace_log_entries': len(self._trace_log.entries)
            }
