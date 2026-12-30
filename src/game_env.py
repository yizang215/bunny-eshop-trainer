# -*- coding: utf-8 -*-
"""《小白兔电商》本机环境探测：游戏目录、buildid、存档目录、缩略图与进程监控."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import psutil

from . import GAME_EXE_NAME, SAVE_SUBDIR, STEAM_APPID

DEFAULT_GAME_DIRS = [
    r"D:\steam\steamapps\common\Bunny eShop",
    r"C:\Program Files (x86)\Steam\steamapps\common\Bunny eShop",
    r"E:\SteamLibrary\steamapps\common\Bunny eShop",
]


@dataclass
class SaveSlotEntry:
    path: str
    filename: str
    slot: Optional[int]
    size: int
    mtime: float
    thumb_path: str = ""
    is_global: bool = False


@dataclass
class GameProcessInfo:
    running: bool = False
    pid: Optional[int] = None
    exe_path: str = ""
    memory_mb: float = 0.0
    create_time: float = 0.0


@dataclass
class GameEnvInfo:
    game_dir: str = ""
    exe_path: str = ""
    build_id: str = ""
    save_dir: str = ""
    slot_saves: List[SaveSlotEntry] = field(default_factory=list)
    global_save: Optional[SaveSlotEntry] = None
    process: GameProcessInfo = field(default_factory=GameProcessInfo)


def detect_steam_install_dir() -> str:
    for d in DEFAULT_GAME_DIRS:
        if os.path.isfile(os.path.join(d, GAME_EXE_NAME)):
            return d
    for drive in ("D:", "C:", "E:", "F:", "G:"):
        for base in (
            os.path.join(drive + "\\", "steam", "steamapps"),
            os.path.join(drive + "\\", "SteamLibrary", "steamapps"),
            os.path.join(drive + "\\", "Program Files (x86)", "Steam", "steamapps"),
        ):
            acf = os.path.join(base, f"appmanifest_{STEAM_APPID}.acf")
            if os.path.isfile(acf):
                try:
                    with open(acf, "r", encoding="utf-8", errors="ignore") as f:
                        txt = f.read()
                    m = re.search(r'"installdir"\s+"([^"]+)"', txt)
                    if m:
                        cand = os.path.join(base, "common", m.group(1))
                        if os.path.isfile(os.path.join(cand, GAME_EXE_NAME)):
                            return cand
                except OSError:
                    pass
    return ""


def read_build_id(game_dir: str) -> str:
    if not game_dir:
        return ""
    steamapps = os.path.dirname(os.path.dirname(game_dir))
    acf = os.path.join(steamapps, f"appmanifest_{STEAM_APPID}.acf")
    if os.path.isfile(acf):
        try:
            with open(acf, "r", encoding="utf-8", errors="ignore") as f:
                txt = f.read()
            m = re.search(r'"buildid"\s+"(\d+)"', txt)
            if m:
                return m.group(1)
        except OSError:
            pass
    return ""


def get_save_dir() -> str:
    home = os.path.expanduser("~")
    return os.path.join(home, "AppData", "LocalLow", *SAVE_SUBDIR)


def list_saves(save_dir: str) -> Tuple[List[SaveSlotEntry], Optional[SaveSlotEntry]]:
    slots: List[SaveSlotEntry] = []
    global_entry: Optional[SaveSlotEntry] = None
    if not save_dir or not os.path.isdir(save_dir):
        return slots, global_entry

    for fn in sorted(os.listdir(save_dir)):
        if not fn.lower().endswith(".nvlsav"):
            continue
        full = os.path.join(save_dir, fn)
        if not os.path.isfile(full):
            continue
        try:
            st = os.stat(full)
        except OSError:
            continue
        if fn.lower() == "global.nvlsav":
            global_entry = SaveSlotEntry(
                path=full,
                filename=fn,
                slot=None,
                size=st.st_size,
                mtime=st.st_mtime,
                is_global=True,
            )
            continue
        m = re.match(r"^(\d+)\.nvlsav$", fn, re.IGNORECASE)
        slot_num = int(m.group(1)) if m else None
        thumb = ""
        if slot_num is not None:
            cand = os.path.join(save_dir, f"nvlmaker_save{slot_num}.jpg")
            if os.path.isfile(cand):
                thumb = cand
        slots.append(
            SaveSlotEntry(
                path=full,
                filename=fn,
                slot=slot_num,
                size=st.st_size,
                mtime=st.st_mtime,
                thumb_path=thumb,
                is_global=False,
            )
        )

    slots.sort(key=lambda x: (x.slot is None, x.slot if x.slot is not None else 9999, x.filename))
    return slots, global_entry


def detect_game_process() -> GameProcessInfo:
    target_lower = GAME_EXE_NAME.lower()
    for proc in psutil.process_iter(["pid", "name", "exe", "memory_info", "create_time"]):
        try:
            name = (proc.info.get("name") or "").lower()
            if name == target_lower:
                mem = proc.info.get("memory_info")
                mem_mb = (mem.rss / (1024 * 1024)) if mem else 0.0
                return GameProcessInfo(
                    running=True,
                    pid=int(proc.info["pid"]),
                    exe_path=str(proc.info.get("exe") or ""),
                    memory_mb=round(mem_mb, 1),
                    create_time=float(proc.info.get("create_time") or 0.0),
                )
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
    return GameProcessInfo(running=False)


def probe_env() -> GameEnvInfo:
    gdir = detect_steam_install_dir()
    exe_p = os.path.join(gdir, GAME_EXE_NAME) if gdir else ""
    sdir = get_save_dir()
    slots, gsave = list_saves(sdir)
    return GameEnvInfo(
        game_dir=gdir,
        exe_path=exe_p if exe_p and os.path.isfile(exe_p) else "",
        build_id=read_build_id(gdir),
        save_dir=sdir,
        slot_saves=slots,
        global_save=gsave,
        process=detect_game_process(),
    )
