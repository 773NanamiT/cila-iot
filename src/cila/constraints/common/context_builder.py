# context_builder.py
"""env/state → context への正規化処理"""

from typing import Dict, Any
from ...utils import _normalize_keys_lower, _norm
from ...utils.normalization.device_normalizer import DeviceNormalizer



def build_context(env: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
    """env と state のキーを小文字化して結合"""
    return {
        **_normalize_keys_lower(env),
        **_normalize_keys_lower(state)
    }


def normalize_device_action(device: str, action: str, state: Dict[str, Any] = None):
    """比較用に正規化（device は保持し action のみ正規化）

    device を DeviceNormalizer.normalize() に通すと、シナリオ devices.yaml の
    読み込み状況によっては unknown に落ちることがあるため、ここでは device は
    生値の正規化（lower/strip）のみに留め、action のみ共通正規化する。
    """
    try:
        normalizer = DeviceNormalizer()
        return _norm(device), normalizer._map_action(action)
    except Exception:
        # fallback to simple normalization
        return _norm(device), _norm(action)
