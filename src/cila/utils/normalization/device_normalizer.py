from typing import Dict, Any, Optional, Tuple
import logging

from ...utils.io.yaml_loader import load_yaml_file
from ...utils.interface.formatter import _norm
from pathlib import Path
import yaml

logger = logging.getLogger(__name__)


class DeviceNormalizer:
    def __init__(self,
                 device_definitions: Optional[Dict[str, Any]] = None,
                 functional_categories: Optional[Dict[str, Any]] = None):
        """
        Initialize DeviceNormalizer.
        
        Args:
            device_definitions: Device definitions (device -> actions). 
                               If None, attempts to load in priority order:
                               1. Scenario-specific devices.yaml (evaluation context)
                               2. src/cila/config/devices.yaml (default fallback)
            functional_categories: NOT USED. Kept for backward compatibility only.
        
        Note:
            - Evaluation runs: use scenario-specific devices.yaml
            - Src runs (tests, interactive): use config/devices.yaml
            - functional_categories parameter is ignored.
        """
        # Load device definitions if not provided
        if device_definitions is None:
            # Priority 1: Try to load scenario-specific devices.yaml
            try:
                import os
                cwd = os.getcwd()
                # print(f"[DeviceNormalizer] Trying to load scenario-specific devices.yaml from CWD: {cwd}")
                device_definitions = load_yaml_file('devices.yaml') or {}
                # if device_definitions:
                #     print("[DeviceNormalizer] Loaded scenario-specific devices.yaml successfully.")
                # else:
                #     print("[DeviceNormalizer] Scenario-specific devices.yaml is empty or not found.")
            except FileNotFoundError:
                # print("[DeviceNormalizer] Scenario-specific devices.yaml not found (FileNotFoundError).")
                device_definitions = None

            # Priority 2: Fallback to src/cila/config/devices.yaml
            if not device_definitions:
                try:
                    base = Path(__file__).resolve().parents[2]  # src/cila
                    p = base / 'config' / 'devices.yaml'
                    # print(f"[DeviceNormalizer] Trying to load default devices.yaml from: {p}")
                    if p.exists():
                        with open(p, 'r', encoding='utf-8') as f:
                            device_definitions = yaml.safe_load(f) or {}
                        # print(f"[DeviceNormalizer] Loaded default devices.yaml from {p}")
                    else:
                        # print(f"[DeviceNormalizer] Default devices.yaml not found at {p}")
                        device_definitions = {}
                except Exception as e:
                    # print(f"[DeviceNormalizer] Failed to load default devices.yaml: {e}")
                    device_definitions = {}

        # Normalize the structure: if device_definitions is a dict with 'devices' key, extract it
        if isinstance(device_definitions, dict) and 'devices' in device_definitions:
            self.device_definitions = device_definitions['devices']
        else:
            self.device_definitions = device_definitions or {}

        # functional_categories is no longer used; kept for compatibility
        self.functional_categories = {}

        # Build reverse alias map for quick lookup
        # For scenario devices.yaml, each key is a device name with 'actions' field.
        # Treat device names as their own aliases.
        self.alias_to_device = {}
        # print("[DeviceNormalizer] alias_to_device keys (normalized):")
        for dev_key, info in self.device_definitions.items():
            norm_key = _norm(dev_key)
            if isinstance(info, dict):
                # devices.yaml format: device_name -> {actions: [...]}
                # Treat the device name itself as an alias
                self.alias_to_device[norm_key] = dev_key
            else:
                # Fallback for other formats
                self.alias_to_device[norm_key] = dev_key
            # print(f"  - '{dev_key}' -> '{norm_key}'")

    def _map_action(self, action: Optional[str]) -> str:
        if action is None:
            return ''
        a = _norm(action)
        # common normalization
        if a in ('on', 'start', 'open', 'enable', 'true', '1', 'turn_on'):
            return 'on'
        if a in ('off', 'stop', 'close', 'disable', 'false', '0', 'turn_off'):
            return 'off'
        # heat/cool variants
        if 'heat' in a or 'heating' in a:
            return 'on'
        if 'cool' in a or 'cooling' in a:
            return 'on'
        # toggle -> unknown intent, leave as 'toggle' so caller can handle
        if 'toggle' in a:
            return 'toggle'
        return a

    def normalize(self, device: Optional[str], action: Optional[str], state: Optional[Dict[str, Any]] = None) -> Tuple[str, str]:
        """
        Normalize an input device name and action into (device_name, action_type).
        
        Returns (device_name, action_type) where device_name is from scenario devices.yaml.
        Returns ('unknown', action_type) if the device cannot be mapped.
        """
        dev_key = _norm(device)
        act_type = self._map_action(action)
        state_lower = {str(k).lower(): v for k, v in (state or {}).items()}

        # Direct alias lookup against scenario devices
        mapped_device = self.alias_to_device.get(dev_key)

        if mapped_device:
            # Device found in scenario devices.yaml
            if act_type == 'toggle':
                # Try to resolve toggle from state using device name
                val = state_lower.get(str(mapped_device).lower())
                if val is None:
                    # Try normalized key as well
                    val = state_lower.get(_norm(mapped_device))
                
                if val is not None:
                    sval = str(val).strip().lower()
                    if sval in ('true', 'on', '1'):
                        return mapped_device, 'off'
                    if sval in ('false', 'off', '0'):
                        return mapped_device, 'on'
                
                # Couldn't resolve toggle
                logger.warning(f"DeviceNormalizer: toggle for '{device}' undecidable from state; leaving as 'toggle'")
                return mapped_device, 'toggle'

            return mapped_device, act_type

        # Device not found in scenario devices or no mapping
        logger.warning(f"DeviceNormalizer: unknown device '{device}' -> mapped to 'unknown'")
        return 'unknown', act_type
