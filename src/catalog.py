# -*- coding: utf-8 -*-
"""本地字典加载器（兼容 PyInstaller sys._MEIPASS 打包路径）."""
from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict, List


def _data_path(filename: str) -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    cand1 = os.path.join(base, "src", "data", filename)
    if os.path.isfile(cand1):
        return cand1
    cand2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", filename)
    return cand2


class GameCatalog:
    def __init__(self) -> None:
        self._data: Dict[str, Any] = {}
        self._load()

    def _load(self) -> None:
        path = _data_path("catalog_zh.json")
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as fp:
                self._data = json.load(fp)
        else:
            self._data = {}

    def character_role(self, name: str) -> str:
        for c in self._data.get("characters", []):
            if c.get("key") == name:
                return str(c.get("role", ""))
        return "游戏角色"

    def sale_index_label(self, key: str) -> str:
        labels = self._data.get("sale_index_labels", {})
        return str(labels.get(key, key))

    def dungeon_label(self, key: str) -> str:
        labels = self._data.get("dungeon_labels", {})
        return str(labels.get(key, key))

    def item_name(self, item_id: int) -> str:
        known = self._data.get("known_items", {})
        return str(known.get(str(item_id), f"商品 #{item_id:03d}"))

    def reference_features(self) -> List[Dict[str, str]]:
        return list(self._data.get("reference_features", []))
