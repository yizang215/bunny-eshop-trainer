# -*- coding: utf-8 -*-
"""SHA256 隔离备份管理器（%LOCALAPPDATA%\\BunnyEshopTrainer\\backups\\ + manifest.json）."""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import shutil
from dataclasses import dataclass
from typing import Dict, List, Optional

from . import APP_ID


def default_backup_root() -> str:
    local = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
    return os.path.join(local, APP_ID, "backups")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest().upper()


@dataclass
class BackupRecord:
    backup_dir: str
    manifest_path: str
    timestamp: str
    reason: str
    files: List[Dict[str, object]]

    @property
    def total_size(self) -> int:
        return sum(int(f.get("size", 0)) for f in self.files)


class BackupManager:
    def __init__(self, root: Optional[str] = None) -> None:
        self.root = root or default_backup_root()

    def ensure_root(self) -> str:
        os.makedirs(self.root, exist_ok=True)
        return self.root

    def backup_files(
        self,
        paths: List[str],
        reason: str = "手动备份",
        game_build: str = "",
        base_dir: Optional[str] = None,
    ) -> BackupRecord:
        self.ensure_root()
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:21]
        bdir = os.path.join(self.root, ts)
        os.makedirs(bdir, exist_ok=True)

        entries: List[Dict[str, object]] = []
        for idx, src in enumerate(paths):
            if not os.path.isfile(src):
                continue
            src_abs = os.path.abspath(src)
            if base_dir:
                try:
                    rel = os.path.relpath(src_abs, os.path.abspath(base_dir))
                    if rel.startswith(".."):
                        rel = f"{idx}_{os.path.basename(src_abs)}"
                except ValueError:
                    rel = f"{idx}_{os.path.basename(src_abs)}"
            else:
                rel = os.path.basename(src_abs)
            dst = os.path.join(bdir, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src_abs, dst)
            h_src = sha256_file(src_abs)
            h_dst = sha256_file(dst)
            if h_src != h_dst:
                raise IOError(f"备份 SHA256 校验失败: {src_abs}")
            entries.append(
                {
                    "rel": rel,
                    "original_path": src_abs,
                    "size": os.path.getsize(dst),
                    "sha256": h_dst,
                }
            )

        manifest = {
            "app": APP_ID,
            "timestamp": ts,
            "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "reason": reason,
            "game_build": game_build,
            "files": entries,
        }
        mpath = os.path.join(bdir, "manifest.json")
        with open(mpath, "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)

        return BackupRecord(
            backup_dir=bdir,
            manifest_path=mpath,
            timestamp=ts,
            reason=reason,
            files=entries,
        )

    def backup_directory(self, save_dir: str, reason: str = "整目录备份", game_build: str = "") -> BackupRecord:
        files: List[str] = []
        if os.path.isdir(save_dir):
            for fn in sorted(os.listdir(save_dir)):
                full = os.path.join(save_dir, fn)
                if os.path.isfile(full) and (
                    fn.lower().endswith(".nvlsav") or fn.lower().endswith(".jpg")
                ):
                    files.append(full)
        return self.backup_files(files, reason=reason, game_build=game_build, base_dir=save_dir)

    def list_backups(self) -> List[BackupRecord]:
        if not os.path.isdir(self.root):
            return []
        recs: List[BackupRecord] = []
        for name in sorted(os.listdir(self.root), reverse=True):
            bdir = os.path.join(self.root, name)
            mpath = os.path.join(bdir, "manifest.json")
            if not os.path.isfile(mpath):
                continue
            try:
                with open(mpath, "r", encoding="utf-8") as f:
                    m = json.load(f)
                recs.append(
                    BackupRecord(
                        backup_dir=bdir,
                        manifest_path=mpath,
                        timestamp=str(m.get("timestamp", name)),
                        reason=str(m.get("reason", "")),
                        files=list(m.get("files", [])),
                    )
                )
            except (OSError, json.JSONDecodeError):
                continue
        return recs

    def restore_backup(self, record: BackupRecord, target_override: Optional[Dict[str, str]] = None) -> List[str]:
        restored: List[str] = []
        for entry in record.files:
            rel = str(entry["rel"])
            expected_sha = str(entry["sha256"]).upper()
            src = os.path.join(record.backup_dir, rel)
            if not os.path.isfile(src):
                raise FileNotFoundError(f"备份文件缺失: {src}")
            if sha256_file(src) != expected_sha:
                raise ValueError(f"备份文件 SHA256 损坏: {src}")
            dst = (target_override or {}).get(rel) or str(entry["original_path"])
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            if sha256_file(dst) != expected_sha:
                raise IOError(f"还原后 SHA256 校验失败: {dst}")
            restored.append(dst)
        return restored

    def verify_backup(self, record: BackupRecord) -> bool:
        for entry in record.files:
            src = os.path.join(record.backup_dir, str(entry["rel"]))
            if not os.path.isfile(src):
                return False
            if sha256_file(src) != str(entry["sha256"]).upper():
                return False
        return True
