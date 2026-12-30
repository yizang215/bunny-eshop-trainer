# -*- coding: utf-8 -*-
"""《小白兔电商》（Bunny eShop）全能修改器 v1.0.0 — PyQt5 深空暖橙现代风单窗口控制台.

支持命令行模式：
    python trainer.py --self-check      # 非 GUI 合成存档往返与模块烟测（JSON 输出）
    python trainer.py --probe           # 只读探测本机游戏安装、buildid、存档目录与进程状态
    python trainer.py --backup-saves    # 对存档目录执行 SHA256 隔离备份
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import tempfile
import traceback
from typing import Dict, List, Optional

_BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
if _BASE_DIR not in sys.path:
    sys.path.insert(0, _BASE_DIR)

from src import APP_ID, APP_NAME, APP_VERSION, GAME_EXE_NAME, STEAM_APPID, SUPPORTED_BUILDID
from src import backup_mgr as bm
from src import catalog as cat_mod
from src import game_env as ge
from src import nvlsav as ns

# --------------------------------------------------------------------------- #
# 深空暖橙胡萝卜主题 QSS（仿宋 + Times New Roman）
# --------------------------------------------------------------------------- #
DARK_QSS = """
* {
    font-family: "Times New Roman", "FangSong", "仿宋", "Microsoft YaHei", serif;
    font-size: 13px;
    color: #F1F5F9;
}
QMainWindow, QWidget#Root {
    background-color: #11131A;
}
QWidget#Banner {
    background-color: #181B25;
    border-bottom: 1px solid #2A3042;
}
QLabel#BannerTitle {
    color: #FFF7ED;
    font-size: 21px;
    font-weight: 600;
}
QLabel#BannerSub {
    color: #9CA3AF;
    font-size: 12px;
}
QLabel#PillOk {
    background-color: #064E3B;
    color: #A7F3D0;
    border: 1px solid #10B981;
    border-radius: 11px;
    padding: 3px 11px;
    font-size: 12px;
}
QLabel#PillLock {
    background-color: #7F1D1D;
    color: #FECACA;
    border: 1px solid #EF4444;
    border-radius: 11px;
    padding: 3px 11px;
    font-size: 12px;
}
QLabel#PillInfo {
    background-color: #431407;
    color: #FED7AA;
    border: 1px solid #F97316;
    border-radius: 11px;
    padding: 3px 11px;
    font-size: 12px;
}
QWidget#Toolbar {
    background-color: #161923;
    border-bottom: 1px solid #2A3042;
}
QTabWidget::pane {
    border: 1px solid #2A3042;
    background-color: #181B25;
    border-radius: 8px;
}
QTabBar::tab {
    background-color: #141720;
    color: #9CA3AF;
    border: 1px solid #2A3042;
    border-bottom: none;
    padding: 8px 18px;
    margin-right: 4px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
}
QTabBar::tab:selected {
    background-color: #181B25;
    color: #FB923C;
    border-top: 2px solid #F97316;
}
QTabBar::tab:hover:!selected {
    background-color: #1E2230;
    color: #F8FAFC;
}
QGroupBox {
    background-color: #1E2230;
    border: 1px solid #2E3448;
    border-radius: 8px;
    margin-top: 12px;
    padding: 12px 12px 10px 12px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #FB923C;
}
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QTextEdit, QPlainTextEdit {
    background-color: #10131C;
    border: 1px solid #3B4257;
    border-radius: 5px;
    padding: 4px 8px;
    color: #F8FAFC;
    selection-background-color: #EA580C;
}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {
    border-color: #F97316;
}
QPushButton {
    background-color: #272D3F;
    border: 1px solid #3B4257;
    border-radius: 6px;
    padding: 6px 13px;
    color: #F1F5F9;
}
QPushButton:hover {
    background-color: #343C54;
    border-color: #FB923C;
}
QPushButton:pressed {
    background-color: #1E2230;
}
QPushButton:disabled {
    color: #6B7280;
    background-color: #171A24;
    border-color: #252B3B;
}
QPushButton#PrimaryBtn {
    background-color: #EA580C;
    border: 1px solid #FB923C;
    color: #FFFFFF;
    font-weight: 600;
    padding: 7px 16px;
}
QPushButton#PrimaryBtn:hover {
    background-color: #F97316;
}
QPushButton#PrimaryBtn:disabled {
    background-color: #431407;
    border-color: #7C2D12;
    color: #9A3412;
}
QPushButton#AccentBtn {
    background-color: #0F766E;
    border: 1px solid #2DD4BF;
    color: #F0FDFA;
}
QPushButton#AccentBtn:hover {
    background-color: #0D9488;
}
QTableWidget {
    background-color: #10131C;
    alternate-background-color: #151925;
    gridline-color: #252B3B;
    border: 1px solid #2E3448;
    border-radius: 6px;
    selection-background-color: #7C2D12;
}
QHeaderView::section {
    background-color: #1E2230;
    color: #FDBA74;
    padding: 6px 8px;
    border: none;
    border-right: 1px solid #2E3448;
    border-bottom: 1px solid #2E3448;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1px solid #4B5563;
    border-radius: 3px;
    background-color: #10131C;
}
QCheckBox::indicator:checked {
    background-color: #F97316;
    border-color: #FDBA74;
}
QStatusBar {
    background-color: #141720;
    color: #9CA3AF;
    border-top: 1px solid #2A3042;
}
QScrollArea {
    border: none;
    background-color: transparent;
}
QScrollBar:vertical {
    background: #141720;
    width: 10px;
}
QScrollBar::handle:vertical {
    background: #374151;
    border-radius: 5px;
    min-height: 24px;
}
"""


# --------------------------------------------------------------------------- #
# CLI 模式
# --------------------------------------------------------------------------- #
def run_self_check() -> int:
    results = {}
    with tempfile.TemporaryDirectory(prefix="bunny_selfcheck_") as tmp:
        # 1. 合成槽位存档往返
        slot = ns.create_demo_slot_save(0)
        p_slot = os.path.join(tmp, "0.nvlsav")
        slot.save(p_slot)
        slot2 = ns.SlotSaveFile.load(p_slot)
        slot2.set_int("money", 9999999)
        slot2.set_item(15, True, 888, True)
        slot2.set_character("兔牙", 100, 3, True)
        slot2.save(p_slot)
        slot3 = ns.SlotSaveFile.load(p_slot)
        assert slot3.get_int("money") == 9999999
        items3 = {it["slot"]: it for it in slot3.get_items() if it["owned"]}
        assert items3[15]["count"] == 888 and items3[15]["onsale"] is True
        chars3 = {c["name"]: c for c in slot3.get_characters()}
        assert chars3["兔牙"]["love"] == 100 and chars3["兔牙"]["partner"] is True
        results["slot_roundtrip"] = "PASS"

        # 2. 合成全局存档往返
        gs = ns.create_demo_global_save()
        p_g = os.path.join(tmp, "global.nvlsav")
        gs.save(p_g)
        gs2 = ns.GlobalSaveFile.load(p_g)
        gs2.set_cg("CG_test_999", True)
        gs2.set_achievement(12, True)
        gs2.save(p_g)
        gs3 = ns.GlobalSaveFile.load(p_g)
        assert gs3.get_cglist().get("CG_test_999") is True
        assert gs3.get_achievements()[12] is True
        results["global_roundtrip"] = "PASS"

        # 3. 备份/校验/还原
        mgr = bm.BackupManager(root=os.path.join(tmp, "backups"))
        rec = mgr.backup_files([p_slot, p_g], reason="selfcheck", base_dir=tmp)
        assert mgr.verify_backup(rec) is True
        orig_sha = bm.sha256_file(p_slot)
        with open(p_slot, "ab") as fp:
            fp.write(b"MOD")
        mgr.restore_backup(rec)
        assert bm.sha256_file(p_slot) == orig_sha
        results["backup_restore"] = "PASS"

    cat = cat_mod.GameCatalog()
    results["catalog_loaded"] = len(cat.reference_features()) > 0
    results["app"] = APP_ID
    results["version"] = APP_VERSION
    results["supported_buildid"] = SUPPORTED_BUILDID
    results["ok"] = True
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0


def run_probe() -> int:
    env = ge.probe_env()
    out = {
        "game_dir": env.game_dir,
        "exe_path": env.exe_path,
        "build_id": env.build_id,
        "supported_buildid": SUPPORTED_BUILDID,
        "save_dir": env.save_dir,
        "slot_count": len(env.slot_saves),
        "slots": [
            {
                "filename": s.filename,
                "slot": s.slot,
                "size": s.size,
                "has_thumb": bool(s.thumb_path),
            }
            for s in env.slot_saves
        ],
        "has_global_save": env.global_save is not None,
        "process": {
            "running": env.process.running,
            "pid": env.process.pid,
            "memory_mb": env.process.memory_mb,
        },
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


def run_backup_saves() -> int:
    env = ge.probe_env()
    if not os.path.isdir(env.save_dir):
        print(json.dumps({"ok": False, "error": f"存档目录不存在: {env.save_dir}"}, ensure_ascii=False))
        return 1
    mgr = bm.BackupManager()
    rec = mgr.backup_directory(env.save_dir, reason="CLI 手动整目录备份", game_build=env.build_id)
    print(
        json.dumps(
            {
                "ok": True,
                "backup_dir": rec.backup_dir,
                "manifest": rec.manifest_path,
                "file_count": len(rec.files),
                "total_size": rec.total_size,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


# --------------------------------------------------------------------------- #
# PyQt5 GUI 主窗口
# --------------------------------------------------------------------------- #
def launch_gui() -> int:
    from PyQt5.QtCore import Qt, QTimer
    from PyQt5.QtGui import QIcon, QPixmap
    from PyQt5.QtWidgets import (
        QApplication,
        QCheckBox,
        QComboBox,
        QDoubleSpinBox,
        QFileDialog,
        QFormLayout,
        QGridLayout,
        QGroupBox,
        QHBoxLayout,
        QHeaderView,
        QLabel,
        QLineEdit,
        QMainWindow,
        QMessageBox,
        QPushButton,
        QScrollArea,
        QSpinBox,
        QStatusBar,
        QTableWidget,
        QTableWidgetItem,
        QTabWidget,
        QTextEdit,
        QVBoxLayout,
        QWidget,
    )

    class TrainerWindow(QMainWindow):
        def __init__(self) -> None:
            super().__init__()
            self.setWindowTitle(f"{APP_NAME} v{APP_VERSION} — Bunny eShop (buildid {SUPPORTED_BUILDID})")
            self.resize(1180, 790)
            ico_path = os.path.join(_BASE_DIR, "bunny_eshop_trainer.ico")
            if os.path.isfile(ico_path):
                self.setWindowIcon(QIcon(ico_path))

            self.env = ge.probe_env()
            self.catalog = cat_mod.GameCatalog()
            self.backup_mgr = bm.BackupManager()
            self.current_slot: Optional[ns.SlotSaveFile] = None
            self.current_slot_thumb: str = ""
            self.current_global: Optional[ns.GlobalSaveFile] = None
            self._item_rows_cache: List[Dict[str, object]] = []
            self._sale_spins: Dict[str, QSpinBox] = {}
            self._dungeon_checks: Dict[str, QCheckBox] = {}

            self._build_ui()
            self._refresh_env_ui()
            self._refresh_backups_table()

            # 定时监控游戏进程防写冲突
            self._timer = QTimer(self)
            self._timer.setInterval(2500)
            self._timer.timeout.connect(self._poll_process)
            self._timer.start()

            # 自动尝试载入首个槽位与全局存档
            if self.env.slot_saves:
                self.slot_combo.setCurrentIndex(0)
                self._load_selected_slot()
            if self.env.global_save:
                self._load_global_save(silent=True)

        # -------------------- UI 骨架 -------------------- #
        def _build_ui(self) -> None:
            root = QWidget(self)
            root.setObjectName("Root")
            self.setCentralWidget(root)
            main_lay = QVBoxLayout(root)
            main_lay.setContentsMargins(0, 0, 0, 0)
            main_lay.setSpacing(0)

            # 顶部 Banner
            banner = QWidget()
            banner.setObjectName("Banner")
            b_lay = QHBoxLayout(banner)
            b_lay.setContentsMargins(18, 12, 18, 12)
            title_box = QVBoxLayout()
            lbl_t = QLabel(f"🐰 {APP_NAME}  v{APP_VERSION}")
            lbl_t.setObjectName("BannerTitle")
            lbl_s = QLabel(
                f"Steam《小白兔电商》Bunny eShop (AppID {STEAM_APPID} · 实测 buildid {SUPPORTED_BUILDID})  |  "
                "NVLMaker .nvlsav 位精确无损读写 + SHA256 隔离备份"
            )
            lbl_s.setObjectName("BannerSub")
            title_box.addWidget(lbl_t)
            title_box.addWidget(lbl_s)
            b_lay.addLayout(title_box, 1)

            self.pill_proc = QLabel("探测中…")
            self.pill_proc.setObjectName("PillInfo")
            self.pill_build = QLabel(f"build {self.env.build_id or '未知'}")
            self.pill_build.setObjectName("PillInfo")
            b_lay.addWidget(self.pill_build)
            b_lay.addWidget(self.pill_proc)
            main_lay.addWidget(banner)

            # 工具栏
            toolbar = QWidget()
            toolbar.setObjectName("Toolbar")
            t_lay = QHBoxLayout(toolbar)
            t_lay.setContentsMargins(16, 8, 16, 8)
            t_lay.setSpacing(8)
            t_lay.addWidget(QLabel("槽位存档:"))
            self.slot_combo = QComboBox()
            self.slot_combo.setMinimumWidth(340)
            self.slot_combo.currentIndexChanged.connect(self._on_slot_combo_changed)
            t_lay.addWidget(self.slot_combo, 1)

            btn_load = QPushButton("载入选中槽位")
            btn_load.clicked.connect(self._load_selected_slot)
            t_lay.addWidget(btn_load)

            btn_browse = QPushButton("浏览 .nvlsav…")
            btn_browse.clicked.connect(self._browse_slot_file)
            t_lay.addWidget(btn_browse)

            btn_refresh = QPushButton("刷新列表")
            btn_refresh.clicked.connect(self._refresh_saves_list)
            t_lay.addWidget(btn_refresh)

            self.btn_save_slot = QPushButton("安全备份并写回当前槽位")
            self.btn_save_slot.setObjectName("PrimaryBtn")
            self.btn_save_slot.clicked.connect(self._save_current_slot)
            t_lay.addWidget(self.btn_save_slot)
            main_lay.addWidget(toolbar)

            # 主标签页
            self.tabs = QTabWidget()
            self.tabs.setContentsMargins(12, 10, 12, 6)
            wrap = QWidget()
            w_lay = QVBoxLayout(wrap)
            w_lay.setContentsMargins(12, 10, 12, 8)
            w_lay.addWidget(self.tabs)
            main_lay.addWidget(wrap, 1)

            self.tabs.addTab(self._build_tab_shop(), "1. 店铺经营与属性")
            self.tabs.addTab(self._build_tab_characters(), "2. 角色好感与支线")
            self.tabs.addTab(self._build_tab_items(), "3. 商品库存与市场")
            self.tabs.addTab(self._build_tab_global(), "4. 全局图鉴与成就")
            self.tabs.addTab(self._build_tab_runtime(), "5. 监控、备份与说明")

            sb = QStatusBar()
            self.setStatusBar(sb)
            sb.showMessage("就绪：修改前请确认游戏已完全退出，写回时会自动执行 SHA256 备份与二次重解析校验。")

        # -------------------- Tab 1: 店铺经营 -------------------- #
        def _build_tab_shop(self) -> QWidget:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            container = QWidget()
            lay = QVBoxLayout(container)
            lay.setSpacing(10)

            # 顶部概览 + 缩略图
            top_row = QHBoxLayout()
            self.thumb_label = QLabel("无缩略图")
            self.thumb_label.setFixedSize(224, 126)
            self.thumb_label.setAlignment(Qt.AlignCenter)
            self.thumb_label.setStyleSheet(
                "background-color:#10131C;border:1px solid #2E3448;border-radius:6px;color:#6B7280;"
            )
            top_row.addWidget(self.thumb_label)

            preset_box = QGroupBox("一键经营预设与快捷操作")
            p_lay = QVBoxLayout(preset_box)
            self.lbl_taskhint = QLabel("当前任务提示：尚未载入存档")
            self.lbl_taskhint.setWordWrap(True)
            self.lbl_taskhint.setStyleSheet("color:#FDBA74;")
            p_lay.addWidget(self.lbl_taskhint)

            b_row = QHBoxLayout()
            for label, fn in [
                ("起步助力 (+50万/满体力)", lambda: self._apply_preset("starter")),
                ("富甲兔商 (9999万/声誉粉丝拉满)", lambda: self._apply_preset("tycoon")),
                ("无忧看剧情 (全能力/扩容/清工单)", lambda: self._apply_preset("story")),
                ("创建演示存档", self._create_demo_into_temp),
            ]:
                btn = QPushButton(label)
                btn.clicked.connect(fn)
                b_row.addWidget(btn)
            p_lay.addLayout(b_row)

            m_row = QHBoxLayout()
            for amt, txt in [
                (100_000, "资金 +10万"),
                (1_000_000, "资金 +100万"),
                (10_000_000, "资金 +1000万"),
                (99_999_999, "资金设为 9999万"),
            ]:
                btn = QPushButton(txt)
                if amt == 99_999_999:
                    btn.clicked.connect(lambda _=False, v=amt: self.sp_money.setValue(v))
                else:
                    btn.clicked.connect(lambda _=False, v=amt: self.sp_money.setValue(min(2_000_000_000, self.sp_money.value() + v)))
                m_row.addWidget(btn)
            self.chk_sync_week_start = QCheckBox("同步本周起始资金/粉丝/声誉/仓库")
            self.chk_sync_week_start.setChecked(True)
            m_row.addWidget(self.chk_sync_week_start)
            p_lay.addLayout(m_row)
            top_row.addWidget(preset_box, 1)
            lay.addLayout(top_row)

            # 双栏核心表单
            grid = QGridLayout()
            grid.setSpacing(10)

            g_fin = QGroupBox("核心经营数值")
            f_fin = QFormLayout(g_fin)
            self.sp_money = self._make_spin(0, 2_000_000_000)
            self.sp_fans = self._make_spin(0, 99_999_999)
            self.sp_fans_var = self._make_spin(-99999, 999999)
            self.sp_fame = self._make_spin(0, 999999)
            self.sp_ap = self._make_spin(0, 9999)
            self.sp_ap_max = self._make_spin(1, 9999)
            ap_row = QHBoxLayout()
            ap_row.addWidget(self.sp_ap)
            ap_row.addWidget(QLabel("/"))
            ap_row.addWidget(self.sp_ap_max)
            btn_ap_full = QPushButton("补满")
            btn_ap_full.clicked.connect(lambda: self.sp_ap.setValue(self.sp_ap_max.value()))
            btn_ap_999 = QPushButton("设为 999")
            btn_ap_999.clicked.connect(lambda: (self.sp_ap_max.setValue(999), self.sp_ap.setValue(999)))
            ap_row.addWidget(btn_ap_full)
            ap_row.addWidget(btn_ap_999)
            f_fin.addRow("资金 (money):", self.sp_money)
            f_fin.addRow("粉丝数 (fans_number):", self.sp_fans)
            f_fin.addRow("粉丝变动 (fans_variability):", self.sp_fans_var)
            f_fin.addRow("店铺声誉 (store_fame):", self.sp_fame)
            f_fin.addRow("行动力 (actionpoint):", ap_row)
            grid.addWidget(g_fin, 0, 0)

            g_cap = QGroupBox("能力、仓库与研发")
            f_cap = QFormLayout(g_cap)
            self.sp_svc_ab = self._make_spin(0, 99999)
            self.sp_res_ab = self._make_spin(0, 99999)
            self.sp_wh_ab = self._make_spin(0, 99999)
            self.sp_wh_size = self._make_spin(0, 99_999_999)
            self.sp_wh_lvl = self._make_spin(0, 999)
            self.sp_wh_temp = self._make_spin(0, 99999)
            f_cap.addRow("客服能力 (service_ability):", self.sp_svc_ab)
            f_cap.addRow("研发能力 (research_ability):", self.sp_res_ab)
            f_cap.addRow("仓库能力 (warehouse_ability):", self.sp_wh_ab)
            f_cap.addRow("仓库容量 (warehouse_size):", self.sp_wh_size)
            f_cap.addRow("仓库等级 (warehouse_level):", self.sp_wh_lvl)
            f_cap.addRow("仓库临时值 (warehouse_temp):", self.sp_wh_temp)
            grid.addWidget(g_cap, 0, 1)

            g_rd = QGroupBox("产品研发与客服工单")
            f_rd = QFormLayout(g_rd)
            self.sp_amt_lvl = self._make_spin(0, 99)
            self.sp_amt_prog = self._make_spin(0, 9999)
            self.sp_taste_lvl = self._make_spin(0, 99)
            self.sp_taste_prog = self._make_spin(0, 9999)
            self.sp_res_lvl = self._make_spin(0, 99)
            self.sp_res_prog = self._make_spin(0, 9999)
            self.sp_svc_num = self._make_spin(0, 9999)
            self.sp_svc_proc = self._make_spin(0, 99999)
            self.sp_svc_today = self._make_spin(0, 9999)
            self.sp_svc_spec = self._make_spin(0, 9999)
            r1 = QHBoxLayout(); r1.addWidget(self.sp_amt_lvl); r1.addWidget(QLabel("进度:")); r1.addWidget(self.sp_amt_prog)
            r2 = QHBoxLayout(); r2.addWidget(self.sp_taste_lvl); r2.addWidget(QLabel("进度:")); r2.addWidget(self.sp_taste_prog)
            r3 = QHBoxLayout(); r3.addWidget(self.sp_res_lvl); r3.addWidget(QLabel("进度:")); r3.addWidget(self.sp_res_prog)
            s_row = QHBoxLayout(); s_row.addWidget(self.sp_svc_num)
            btn_clr_svc = QPushButton("清零待处理")
            btn_clr_svc.clicked.connect(lambda: self.sp_svc_num.setValue(0))
            s_row.addWidget(btn_clr_svc)
            f_rd.addRow("产量等级 (amount_level):", r1)
            f_rd.addRow("口味等级 (taste_level):", r2)
            f_rd.addRow("研发等级 (research_level):", r3)
            f_rd.addRow("待处理客服 (service_number):", s_row)
            f_rd.addRow("累计处理客服 (processed_service):", self.sp_svc_proc)
            f_rd.addRow("今日客服 (service_today):", self.sp_svc_today)
            f_rd.addRow("特殊客服 (service_special):", self.sp_svc_spec)
            grid.addWidget(g_rd, 1, 0)

            g_prog = QGroupBox("日期、周目与功能解锁开关")
            f_prog = QFormLayout(g_prog)
            self.sp_year = self._make_spin(2000, 2100)
            self.sp_month = self._make_spin(1, 12)
            self.sp_date = self._make_spin(1, 31)
            self.sp_week = self._make_spin(0, 999)
            self.sp_day = self._make_spin(0, 7)
            self.sp_stage = self._make_spin(0, 99)
            self.sp_status = self._make_spin(0, 99)
            self.sp_route = self._make_spin(0, 99)
            d_row = QHBoxLayout()
            d_row.addWidget(self.sp_year); d_row.addWidget(QLabel("-"))
            d_row.addWidget(self.sp_month); d_row.addWidget(QLabel("-"))
            d_row.addWidget(self.sp_date)
            w_row = QHBoxLayout()
            w_row.addWidget(QLabel("周:")); w_row.addWidget(self.sp_week)
            w_row.addWidget(QLabel("日:")); w_row.addWidget(self.sp_day)
            st_row = QHBoxLayout()
            st_row.addWidget(QLabel("Stage:")); st_row.addWidget(self.sp_stage)
            st_row.addWidget(QLabel("Status:")); st_row.addWidget(self.sp_status)
            st_row.addWidget(QLabel("Route:")); st_row.addWidget(self.sp_route)
            self.chk_ngp = QCheckBox("二周目 (isNewGamePlus)")
            self.chk_open_dungeon = QCheckBox("开放探索 (DungeonOpen)")
            self.chk_open_market = QCheckBox("开放市场 (MarketOpen)")
            self.chk_open_goout = QCheckBox("开放外出 (GoOutOpen)")
            f_prog.addRow("游戏日期:", d_row)
            f_prog.addRow("周 / 日:", w_row)
            f_prog.addRow("阶段与路线:", st_row)
            f_prog.addRow("", self.chk_ngp)
            f_prog.addRow("", self.chk_open_dungeon)
            f_prog.addRow("", self.chk_open_market)
            f_prog.addRow("", self.chk_open_goout)
            grid.addWidget(g_prog, 1, 1)

            lay.addLayout(grid)
            lay.addStretch(1)
            scroll.setWidget(container)
            return scroll

        # -------------------- Tab 2: 角色好感 -------------------- #
        def _build_tab_characters(self) -> QWidget:
            w = QWidget()
            lay = QVBoxLayout(w)
            btn_row = QHBoxLayout()
            b1 = QPushButton("全员好感设为 100")
            b1.clicked.connect(lambda: self._batch_chars(set_love=100))
            b2 = QPushButton("全员好感 +10")
            b2.clicked.connect(lambda: self._batch_chars(add_love=10))
            b3 = QPushButton("全员设为伙伴 (partner=True)")
            b3.clicked.connect(lambda: self._batch_chars(set_partner=True))
            b4 = QPushButton("全员支线阶段 +1")
            b4.clicked.connect(lambda: self._batch_chars(add_subtask=1))
            btn_row.addWidget(b1)
            btn_row.addWidget(b2)
            btn_row.addWidget(b3)
            btn_row.addWidget(b4)
            btn_row.addStretch(1)
            lay.addLayout(btn_row)

            self.tbl_chars = QTableWidget(0, 5)
            self.tbl_chars.setAlternatingRowColors(True)
            self.tbl_chars.setHorizontalHeaderLabels(["角色名", "定位说明", "好感度 (love)", "支线阶段 (subtask)", "伙伴状态 (partner)"])
            self.tbl_chars.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            lay.addWidget(self.tbl_chars, 1)
            return w

        # -------------------- Tab 3: 商品与市场 -------------------- #
        def _build_tab_items(self) -> QWidget:
            w = QWidget()
            lay = QVBoxLayout(w)

            # 筛选与快捷操作
            bar = QHBoxLayout()
            self.ed_item_search = QLineEdit()
            self.ed_item_search.setPlaceholderText("按商品 ID 或名称检索…")
            self.ed_item_search.textChanged.connect(self._render_items_table)
            self.chk_owned_only = QCheckBox("仅显示已拥有")
            self.chk_owned_only.setChecked(True)
            self.chk_owned_only.stateChanged.connect(self._render_items_table)
            bar.addWidget(self.ed_item_search, 1)
            bar.addWidget(self.chk_owned_only)

            b_add999 = QPushButton("已拥有补货 +999")
            b_add999.clicked.connect(lambda: self._batch_items(add_count=999, owned_only=True))
            b_unlock_all = QPushButton("解锁全部 203 槽位(库存 99)")
            b_unlock_all.clicked.connect(self._unlock_all_items)
            b_on = QPushButton("已拥有全部上架")
            b_on.clicked.connect(lambda: self._batch_items(set_onsale=True, owned_only=True))
            b_off = QPushButton("已拥有全部下架")
            b_off.clicked.connect(lambda: self._batch_items(set_onsale=False, owned_only=True))
            bar.addWidget(b_add999)
            bar.addWidget(b_unlock_all)
            bar.addWidget(b_on)
            bar.addWidget(b_off)
            lay.addLayout(bar)

            self.tbl_items = QTableWidget(0, 7)
            self.tbl_items.setAlternatingRowColors(True)
            self.tbl_items.setHorizontalHeaderLabels(["槽位 ID", "名称（未查明按 ID 显示）", "已拥有", "库存 (count)", "在售 (onsale)", "上周订单", "累计进货"])
            self.tbl_items.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
            self.tbl_items.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
            lay.addWidget(self.tbl_items, 2)

            # 下半部分：市场热度 + 探索地图
            bottom = QHBoxLayout()
            g_sale = QGroupBox("品类市场热度 (sale_index)")
            sg_lay = QVBoxLayout(g_sale)
            sale_btn = QPushButton("一键所有品类热度拉满 (100)")
            sale_btn.clicked.connect(lambda: [sp.setValue(100) for sp in self._sale_spins.values()])
            sg_lay.addWidget(sale_btn)
            self.sale_grid = QGridLayout()
            keys = [f"type{i}" for i in range(1, 19)] + ["advfree", "advpay", "basic"]
            for idx, k in enumerate(keys):
                sp = self._make_spin(0, 999)
                self._sale_spins[k] = sp
                r, c = divmod(idx, 3)
                self.sale_grid.addWidget(QLabel(self.catalog.sale_index_label(k)), r, c * 2)
                self.sale_grid.addWidget(sp, r, c * 2 + 1)
            sg_lay.addLayout(self.sale_grid)
            bottom.addWidget(g_sale, 3)

            g_dg = QGroupBox("探索地图解锁 (dungeon)")
            dg_lay = QVBoxLayout(g_dg)
            for i in range(1, 6):
                k = f"map{i}"
                cb = QCheckBox(self.catalog.dungeon_label(k))
                self._dungeon_checks[k] = cb
                dg_lay.addWidget(cb)
            b_dg_all = QPushButton("一键开启全部地图")
            b_dg_all.clicked.connect(lambda: [cb.setChecked(True) for cb in self._dungeon_checks.values()])
            dg_lay.addWidget(b_dg_all)
            dg_lay.addStretch(1)
            bottom.addWidget(g_dg, 1)
            lay.addLayout(bottom, 1)
            return w

        # -------------------- Tab 4: 全局图鉴与成就 -------------------- #
        def _build_tab_global(self) -> QWidget:
            w = QWidget()
            lay = QVBoxLayout(w)

            bar = QHBoxLayout()
            self.lbl_global_stat = QLabel("尚未载入 global.nvlsav")
            self.lbl_global_stat.setStyleSheet("color:#FDBA74;")
            bar.addWidget(self.lbl_global_stat, 1)
            b_gload = QPushButton("载入 global.nvlsav")
            b_gload.clicked.connect(lambda: self._load_global_save(silent=False))
            b_gopen = QPushButton("浏览其他 global…")
            b_gopen.clicked.connect(self._browse_global_file)
            self.btn_save_global = QPushButton("安全备份并写回 global.nvlsav")
            self.btn_save_global.setObjectName("AccentBtn")
            self.btn_save_global.clicked.connect(self._save_global_save)
            bar.addWidget(b_gload)
            bar.addWidget(b_gopen)
            bar.addWidget(self.btn_save_global)
            lay.addLayout(bar)

            # 全局系统设置
            g_sys = QGroupBox("全局系统设置")
            s_lay = QHBoxLayout(g_sys)
            self.sp_auto_speed = QDoubleSpinBox()
            self.sp_auto_speed.setRange(1.0, 500.0)
            self.cb_lang = QComboBox()
            self.cb_lang.setEditable(True)
            self.cb_lang.addItems(["schinese", "tchinese", "english", "japanese"])
            self.chk_joykey = QCheckBox("启用手柄按键提示 (use_joykey)")
            s_lay.addWidget(QLabel("自动播放速度 (autoModeSpeed):"))
            s_lay.addWidget(self.sp_auto_speed)
            s_lay.addWidget(QLabel("语言 (language):"))
            s_lay.addWidget(self.cb_lang)
            s_lay.addWidget(self.chk_joykey)
            s_lay.addStretch(1)
            lay.addWidget(g_sys)

            mid = QHBoxLayout()
            # CG 表
            g_cg = QGroupBox("CG 图鉴 (cglist — 当前存档已登记条目)")
            cg_lay = QVBoxLayout(g_cg)
            cg_top = QHBoxLayout()
            self.ed_cg_search = QLineEdit()
            self.ed_cg_search.setPlaceholderText("检索 CG 名…")
            self.ed_cg_search.textChanged.connect(self._render_cg_table)
            b_cg_all = QPushButton("全部设为已解锁")
            b_cg_all.clicked.connect(self._unlock_all_known_cgs)
            cg_top.addWidget(self.ed_cg_search, 1)
            cg_top.addWidget(b_cg_all)
            cg_lay.addLayout(cg_top)
            self.tbl_cg = QTableWidget(0, 2)
            self.tbl_cg.setAlternatingRowColors(True)
            self.tbl_cg.setHorizontalHeaderLabels(["CG 标识", "已解锁"])
            self.tbl_cg.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
            cg_lay.addWidget(self.tbl_cg, 1)
            mid.addWidget(g_cg, 1)

            # 成就表
            g_ach = QGroupBox("游戏内成就 (achievement · 共 70 项)")
            ach_lay = QVBoxLayout(g_ach)
            ach_top = QHBoxLayout()
            self.lbl_ach_cnt = QLabel("已解锁: 0 / 70")
            b_ach_all = QPushButton("一键全 70 项成就解锁")
            b_ach_all.clicked.connect(lambda: self._set_all_achievements(True))
            b_ach_clr = QPushButton("全部重置")
            b_ach_clr.clicked.connect(lambda: self._set_all_achievements(False))
            ach_top.addWidget(self.lbl_ach_cnt, 1)
            ach_top.addWidget(b_ach_all)
            ach_top.addWidget(b_ach_clr)
            ach_lay.addLayout(ach_top)
            self.tbl_ach = QTableWidget(0, 2)
            self.tbl_ach.setAlternatingRowColors(True)
            self.tbl_ach.setHorizontalHeaderLabels(["成就编号", "已解锁"])
            self.tbl_ach.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
            ach_lay.addWidget(self.tbl_ach, 1)
            mid.addWidget(g_ach, 1)

            lay.addLayout(mid, 1)
            note = QLabel(
                "说明：cglist 仅操作存档内已登记的键（不臆造未知键名）。"
                "修改游戏内成就与 global.nvlsav 不保证自动触发 Steam 云端成就弹窗，请先退出游戏并备份。"
            )
            note.setStyleSheet("color:#9CA3AF;font-size:12px;")
            lay.addWidget(note)
            return w

        # -------------------- Tab 5: 监控、备份与说明 -------------------- #
        def _build_tab_runtime(self) -> QWidget:
            w = QWidget()
            lay = QVBoxLayout(w)

            g_env = QGroupBox("本机环境与防冲突监控")
            e_lay = QFormLayout(g_env)
            self.lbl_env_game = QLabel(self.env.game_dir or "未检测到")
            self.lbl_env_save = QLabel(self.env.save_dir or "未检测到")
            self.lbl_env_proc = QLabel("未运行")
            self.lbl_backup_root = QLabel(self.backup_mgr.root)
            btn_row = QHBoxLayout()
            b_open_save = QPushButton("打开存档目录")
            b_open_save.clicked.connect(lambda: os.startfile(self.env.save_dir) if os.path.isdir(self.env.save_dir) else None)
            b_open_bak = QPushButton("打开备份目录")
            b_open_bak.clicked.connect(lambda: os.startfile(self.backup_mgr.ensure_root()))
            b_bak_now = QPushButton("一键整目录 SHA256 备份")
            b_bak_now.setObjectName("PrimaryBtn")
            b_bak_now.clicked.connect(self._backup_all_now)
            btn_row.addWidget(b_open_save)
            btn_row.addWidget(b_open_bak)
            btn_row.addWidget(b_bak_now)
            btn_row.addStretch(1)
            e_lay.addRow("游戏安装目录:", self.lbl_env_game)
            e_lay.addRow("存档目录:", self.lbl_env_save)
            e_lay.addRow("备份隔离目录:", self.lbl_backup_root)
            e_lay.addRow("进程状态:", self.lbl_env_proc)
            e_lay.addRow("", btn_row)
            lay.addWidget(g_env)

            g_bak = QGroupBox("SHA256 隔离备份记录（含校验与一键还原）")
            bk_lay = QVBoxLayout(g_bak)
            self.tbl_backups = QTableWidget(0, 5)
            self.tbl_backups.setAlternatingRowColors(True)
            self.tbl_backups.setHorizontalHeaderLabels(["时间戳", "原因", "文件数", "总大小 (KB)", "状态"])
            self.tbl_backups.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            bk_lay.addWidget(self.tbl_backups, 1)
            bk_btns = QHBoxLayout()
            b_vfy = QPushButton("校验选中备份")
            b_vfy.clicked.connect(self._verify_selected_backup)
            b_rst = QPushButton("还原选中备份")
            b_rst.clicked.connect(self._restore_selected_backup)
            b_ref = QPushButton("刷新备份列表")
            b_ref.clicked.connect(self._refresh_backups_table)
            bk_btns.addWidget(b_vfy)
            bk_btns.addWidget(b_rst)
            bk_btns.addWidget(b_ref)
            bk_btns.addStretch(1)
            bk_lay.addLayout(bk_btns)
            lay.addWidget(g_bak, 1)

            g_ref = QGroupBox("功能对照表与安全操作提示（Steam 云防回滚）")
            r_lay = QVBoxLayout(g_ref)
            tips = QTextEdit()
            tips.setReadOnly(True)
            tips.setMaximumHeight(165)
            lines = [
                "【标准操作流程】1) 完全退出游戏 → 2) 选择槽位存档并修改 → 3) 点击「安全备份并写回」 → 4) 重新启动游戏读档（Steam 云会自动以上传最新本地存档为准）。",
                "【为何不默认做内存注入】NVLMaker 引擎在读档时会将全部核心变量还原自 `*.nvlsav`（`buf1` 内的 `f` 字典），离线位精确修改比脆弱的 RVA 内存挂钩更稳定、跨更新容错更高。",
                "【已核验支持功能】",
            ]
            for it in self.catalog.reference_features():
                lines.append(f"  · [{it['category']}] {it['name']} —— {it['desc']}")
            tips.setPlainText("\n".join(lines))
            r_lay.addWidget(tips)
            lay.addWidget(g_ref)
            return w

        # -------------------- 工具与联动 -------------------- #
        def _make_spin(self, lo: int, hi: int) -> QSpinBox:
            sp = QSpinBox()
            sp.setRange(lo, hi)
            sp.setSingleStep(1)
            return sp

        def _poll_process(self) -> None:
            self.env.process = ge.detect_game_process()
            self._update_proc_badge()

        def _update_proc_badge(self) -> None:
            p = self.env.process
            if p.running:
                self.pill_proc.setText(f"🔒 游戏运行中 (PID {p.pid} · {p.memory_mb} MB) · 已锁写")
                self.pill_proc.setObjectName("PillLock")
                self.lbl_env_proc.setText(f"运行中（PID {p.pid}，内存 {p.memory_mb} MB）— 请先退出游戏再写回存档")
                self.btn_save_slot.setEnabled(False)
                self.btn_save_global.setEnabled(False)
            else:
                self.pill_proc.setText("✓ 未运行 · 可安全写入")
                self.pill_proc.setObjectName("PillOk")
                self.lbl_env_proc.setText("未运行（可安全写回存档）")
                self.btn_save_slot.setEnabled(self.current_slot is not None)
                self.btn_save_global.setEnabled(self.current_global is not None)
            self.pill_proc.style().unpolish(self.pill_proc)
            self.pill_proc.style().polish(self.pill_proc)

        def _refresh_env_ui(self) -> None:
            self._refresh_saves_list()
            self._update_proc_badge()

        def _refresh_saves_list(self) -> None:
            self.env.slot_saves, self.env.global_save = ge.list_saves(self.env.save_dir)
            self.slot_combo.blockSignals(True)
            self.slot_combo.clear()
            for entry in self.env.slot_saves:
                dt = datetime.datetime.fromtimestamp(entry.mtime).strftime("%m-%d %H:%M")
                label = f"{entry.filename}  |  {entry.size // 1024} KB  |  {dt}"
                try:
                    sf = ns.SlotSaveFile.load(entry.path)
                    sm = sf.summary()
                    label = (
                        f"槽位 {entry.filename}  |  第{sm['week']}周 Day{sm['day']}  |  "
                        f"资金 {sm['money']:,}  |  粉丝 {sm['fans']:,}  |  {dt}"
                    )
                except Exception:
                    pass
                self.slot_combo.addItem(label, entry)
            self.slot_combo.blockSignals(False)
            if not self.env.slot_saves:
                self.slot_combo.addItem("（未检测到存档，可点击「浏览 .nvlsav…」或「创建演示存档」）", None)

        def _on_slot_combo_changed(self, idx: int) -> None:
            pass

        def _load_selected_slot(self) -> None:
            entry = self.slot_combo.currentData()
            if entry is None:
                return
            self._load_slot_path(entry.path, entry.thumb_path)

        def _browse_slot_file(self) -> None:
            start = self.env.save_dir if os.path.isdir(self.env.save_dir) else os.path.expanduser("~")
            path, _ = QFileDialog.getOpenFileName(self, "选择槽位存档 (*.nvlsav)", start, "NVLMaker Save (*.nvlsav)")
            if not path:
                return
            thumb = ""
            if os.path.basename(path).lower().endswith(".nvlsav"):
                stem = os.path.splitext(os.path.basename(path))[0]
                if stem.isdigit():
                    cand = os.path.join(os.path.dirname(path), f"nvlmaker_save{stem}.jpg")
                    if os.path.isfile(cand):
                        thumb = cand
            self._load_slot_path(path, thumb)

        def _load_slot_path(self, path: str, thumb_path: str = "") -> None:
            try:
                sf = ns.SlotSaveFile.load(path)
                self.current_slot = sf
                self.current_slot_thumb = thumb_path
                self._populate_slot_ui(sf, thumb_path)
                self._update_proc_badge()
                self.statusBar().showMessage(f"已载入槽位存档: {path}")
            except Exception as exc:
                QMessageBox.critical(self, "载入失败", f"无法解析存档：\n{path}\n\n错误：{exc}")

        def _create_demo_into_temp(self) -> None:
            out_dir = os.path.join(tempfile.gettempdir(), "bunny_eshop_demo")
            os.makedirs(out_dir, exist_ok=True)
            demo_path = os.path.join(out_dir, "demo_0.nvlsav")
            sf = ns.create_demo_slot_save(0)
            sf.save(demo_path)
            self.current_slot = ns.SlotSaveFile.load(demo_path)
            self._populate_slot_ui(self.current_slot, "")
            self._update_proc_badge()
            self.statusBar().showMessage(f"已生成并载入隔离演示存档: {demo_path}")

        def _populate_slot_ui(self, sf: ns.SlotSaveFile, thumb_path: str) -> None:
            if thumb_path and os.path.isfile(thumb_path):
                pm = QPixmap(thumb_path).scaled(self.thumb_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
                self.thumb_label.setPixmap(pm)
            else:
                self.thumb_label.clear()
                self.thumb_label.setText("无缩略图")

            self.lbl_taskhint.setText(f"当前任务提示：{sf.get_str('taskhint') or '（空）'}")
            self.sp_money.setValue(sf.get_int("money"))
            self.sp_fans.setValue(sf.get_int("fans_number"))
            self.sp_fans_var.setValue(sf.get_int("fans_variability"))
            self.sp_fame.setValue(sf.get_int("store_fame"))
            self.sp_ap.setValue(sf.get_int("actionpoint"))
            self.sp_ap_max.setValue(max(1, sf.get_int("actionpoint_max", 40)))

            self.sp_svc_ab.setValue(sf.get_int("service_ability"))
            self.sp_res_ab.setValue(sf.get_int("research_ability"))
            self.sp_wh_ab.setValue(sf.get_int("warehouse_ability"))
            self.sp_wh_size.setValue(sf.get_int("warehouse_size"))
            self.sp_wh_lvl.setValue(sf.get_int("warehouse_level"))
            self.sp_wh_temp.setValue(sf.get_int("warehouse_temp"))

            self.sp_amt_lvl.setValue(sf.get_int("amount_level"))
            self.sp_amt_prog.setValue(sf.get_int("amount_progress"))
            self.sp_taste_lvl.setValue(sf.get_int("taste_level"))
            self.sp_taste_prog.setValue(sf.get_int("taste_progress"))
            self.sp_res_lvl.setValue(sf.get_int("research_level"))
            self.sp_res_prog.setValue(sf.get_int("research_progress"))

            self.sp_svc_num.setValue(sf.get_int("service_number"))
            self.sp_svc_proc.setValue(sf.get_int("processed_service"))
            self.sp_svc_today.setValue(sf.get_int("service_today"))
            self.sp_svc_spec.setValue(sf.get_int("service_special"))

            self.sp_year.setValue(max(2000, sf.get_int("Year", 2020)))
            self.sp_month.setValue(max(1, min(12, sf.get_int("Month", 1))))
            self.sp_date.setValue(max(1, min(31, sf.get_int("Date", 1))))
            self.sp_week.setValue(sf.get_int("Week"))
            self.sp_day.setValue(sf.get_int("Day"))
            self.sp_stage.setValue(sf.get_int("Stage"))
            self.sp_status.setValue(sf.get_int("Status"))
            self.sp_route.setValue(sf.get_int("story_route"))
            self.chk_ngp.setChecked(sf.get_bool("isNewGamePlus"))
            self.chk_open_dungeon.setChecked(sf.get_int("DungeonOpen") != 0)
            self.chk_open_market.setChecked(sf.get_int("MarketOpen") != 0)
            self.chk_open_goout.setChecked(sf.get_int("GoOutOpen") != 0)

            # 角色表
            chars = sf.get_characters()
            self.tbl_chars.setRowCount(len(chars))
            for r, c in enumerate(chars):
                name_item = QTableWidgetItem(c["name"])
                name_item.setFlags(name_item.flags() & ~Qt.ItemIsEditable)
                role_item = QTableWidgetItem(self.catalog.character_role(c["name"]))
                role_item.setFlags(role_item.flags() & ~Qt.ItemIsEditable)
                sp_love = self._make_spin(-999, 99999)
                sp_love.setValue(c["love"])
                sp_sub = self._make_spin(-99, 999)
                sp_sub.setValue(c["subtask"])
                cb_pt = QCheckBox()
                cb_pt.setChecked(bool(c["partner"]))
                cb_wrap = QWidget()
                cw_l = QHBoxLayout(cb_wrap)
                cw_l.setAlignment(Qt.AlignCenter)
                cw_l.setContentsMargins(0, 0, 0, 0)
                cw_l.addWidget(cb_pt)
                self.tbl_chars.setItem(r, 0, name_item)
                self.tbl_chars.setItem(r, 1, role_item)
                self.tbl_chars.setCellWidget(r, 2, sp_love)
                self.tbl_chars.setCellWidget(r, 3, sp_sub)
                self.tbl_chars.setCellWidget(r, 4, cb_wrap)

            # 商品表缓存
            self._item_rows_cache = sf.get_items()
            self._render_items_table()

            # 市场热度 & 地图
            s_idx = sf.get_sale_index()
            for k, sp in self._sale_spins.items():
                sp.setValue(s_idx.get(k, 0))
            dg = sf.get_dungeon()
            for k, cb in self._dungeon_checks.items():
                cb.setChecked(dg.get(k, 0) != 0)

        def _render_items_table(self) -> None:
            kw = self.ed_item_search.text().strip().lower()
            owned_only = self.chk_owned_only.isChecked()
            rows = []
            for it in self._item_rows_cache:
                if owned_only and not it["owned"]:
                    continue
                nm = self.catalog.item_name(int(it["id"]))
                if kw and kw not in str(it["slot"]) and kw not in nm.lower():
                    continue
                rows.append((it, nm))
            self.tbl_items.setRowCount(len(rows))
            for r, (it, nm) in enumerate(rows):
                slot_id = int(it["slot"])
                c_id = QTableWidgetItem(str(slot_id))
                c_id.setData(Qt.UserRole, slot_id)
                c_id.setFlags(c_id.flags() & ~Qt.ItemIsEditable)
                c_nm = QTableWidgetItem(nm)
                c_nm.setFlags(c_nm.flags() & ~Qt.ItemIsEditable)

                cb_own = QCheckBox()
                cb_own.setChecked(bool(it["owned"]))
                cb_own.stateChanged.connect(lambda st, item=it: item.__setitem__("owned", st == Qt.Checked))
                w_own = self._center_widget(cb_own)

                sp_cnt = self._make_spin(0, 999999)
                sp_cnt.setValue(int(it["count"]))
                sp_cnt.valueChanged.connect(lambda val, item=it: item.__setitem__("count", int(val)))

                cb_sale = QCheckBox()
                cb_sale.setChecked(bool(it["onsale"]))
                cb_sale.stateChanged.connect(lambda st, item=it: item.__setitem__("onsale", st == Qt.Checked))
                w_sale = self._center_widget(cb_sale)

                c_last = QTableWidgetItem(str(it["order_lastweek"]))
                c_last.setFlags(c_last.flags() & ~Qt.ItemIsEditable)
                c_pur = QTableWidgetItem(str(it["purchased_number"]))
                c_pur.setFlags(c_pur.flags() & ~Qt.ItemIsEditable)

                self.tbl_items.setItem(r, 0, c_id)
                self.tbl_items.setItem(r, 1, c_nm)
                self.tbl_items.setCellWidget(r, 2, w_own)
                self.tbl_items.setCellWidget(r, 3, sp_cnt)
                self.tbl_items.setCellWidget(r, 4, w_sale)
                self.tbl_items.setItem(r, 5, c_last)
                self.tbl_items.setItem(r, 6, c_pur)

        def _center_widget(self, child: QWidget) -> QWidget:
            wrap = QWidget()
            l = QHBoxLayout(wrap)
            l.setAlignment(Qt.AlignCenter)
            l.setContentsMargins(0, 0, 0, 0)
            l.addWidget(child)
            return wrap

        def _apply_preset(self, kind: str) -> None:
            if self.current_slot is None:
                QMessageBox.information(self, "提示", "请先载入一个槽位存档。")
                return
            if kind == "starter":
                self.sp_money.setValue(min(2_000_000_000, self.sp_money.value() + 500_000))
                self.sp_fans.setValue(max(self.sp_fans.value(), 2000))
                self.sp_fame.setValue(max(self.sp_fame.value(), 300))
                self.sp_ap_max.setValue(max(self.sp_ap_max.value(), 100))
                self.sp_ap.setValue(self.sp_ap_max.value())
                self.statusBar().showMessage("已应用「起步助力」预设（尚未写回，请点击右上角保存按钮）。")
            elif kind == "tycoon":
                self.sp_money.setValue(99_999_999)
                self.sp_fans.setValue(999_999)
                self.sp_fame.setValue(9999)
                self.sp_wh_size.setValue(max(self.sp_wh_size.value(), 99999))
                self.sp_ap_max.setValue(999)
                self.sp_ap.setValue(999)
                self.statusBar().showMessage("已应用「富甲兔商」预设（尚未写回，请点击右上角保存按钮）。")
            elif kind == "story":
                self.sp_ap_max.setValue(999)
                self.sp_ap.setValue(999)
                self.sp_svc_ab.setValue(max(self.sp_svc_ab.value(), 999))
                self.sp_res_ab.setValue(max(self.sp_res_ab.value(), 999))
                self.sp_wh_ab.setValue(max(self.sp_wh_ab.value(), 999))
                self.sp_wh_size.setValue(max(self.sp_wh_size.value(), 50000))
                self.sp_svc_num.setValue(0)
                self.statusBar().showMessage("已应用「无忧看剧情」预设（尚未写回，请点击右上角保存按钮）。")

        def _batch_chars(self, set_love=None, add_love=0, set_partner=None, add_subtask=0) -> None:
            for r in range(self.tbl_chars.rowCount()):
                sp_l = self.tbl_chars.cellWidget(r, 2)
                sp_s = self.tbl_chars.cellWidget(r, 3)
                cw = self.tbl_chars.cellWidget(r, 4)
                cb = cw.findChild(QCheckBox) if cw else None
                if set_love is not None:
                    sp_l.setValue(set_love)
                elif add_love:
                    sp_l.setValue(sp_l.value() + add_love)
                if add_subtask:
                    sp_s.setValue(sp_s.value() + add_subtask)
                if set_partner is not None and cb is not None:
                    cb.setChecked(set_partner)

        def _batch_items(self, add_count=0, set_onsale=None, owned_only=True) -> None:
            for it in self._item_rows_cache:
                if owned_only and not it["owned"]:
                    continue
                if add_count:
                    it["count"] = min(999999, int(it["count"]) + add_count)
                if set_onsale is not None:
                    it["onsale"] = bool(set_onsale)
            self._render_items_table()

        def _unlock_all_items(self) -> None:
            for it in self._item_rows_cache:
                if not it["owned"]:
                    it["owned"] = True
                    it["count"] = 99
                    it["onsale"] = False
            self._render_items_table()
            self.statusBar().showMessage("已勾选解锁全部 203 个商品槽位（写回前请确认库存需求）。")

        def _collect_slot_ui_into_save(self, sf: ns.SlotSaveFile) -> None:
            sf.set_int("money", self.sp_money.value())
            sf.set_int("fans_number", self.sp_fans.value())
            sf.set_int("fans_variability", self.sp_fans_var.value())
            sf.set_int("store_fame", self.sp_fame.value())
            sf.set_int("actionpoint", self.sp_ap.value())
            sf.set_int("actionpoint_max", self.sp_ap_max.value())
            sf.set_int("service_ability", self.sp_svc_ab.value())
            sf.set_int("research_ability", self.sp_res_ab.value())
            sf.set_int("warehouse_ability", self.sp_wh_ab.value())
            sf.set_int("warehouse_size", self.sp_wh_size.value())
            sf.set_int("warehouse_level", self.sp_wh_lvl.value())
            sf.set_int("warehouse_temp", self.sp_wh_temp.value())
            sf.set_int("amount_level", self.sp_amt_lvl.value())
            sf.set_int("amount_progress", self.sp_amt_prog.value())
            sf.set_int("taste_level", self.sp_taste_lvl.value())
            sf.set_int("taste_progress", self.sp_taste_prog.value())
            sf.set_int("research_level", self.sp_res_lvl.value())
            sf.set_int("research_progress", self.sp_res_prog.value())
            sf.set_int("service_number", self.sp_svc_num.value())
            sf.set_int("processed_service", self.sp_svc_proc.value())
            sf.set_int("service_today", self.sp_svc_today.value())
            sf.set_int("service_special", self.sp_svc_spec.value())
            sf.set_int("Year", self.sp_year.value())
            sf.set_int("Month", self.sp_month.value())
            sf.set_int("Date", self.sp_date.value())
            sf.set_int("Week", self.sp_week.value())
            sf.set_int("Day", self.sp_day.value())
            sf.set_int("Stage", self.sp_stage.value())
            sf.set_int("Status", self.sp_status.value())
            sf.set_int("story_route", self.sp_route.value())
            sf.set_bool("isNewGamePlus", self.chk_ngp.isChecked())
            sf.set_int("DungeonOpen", 1 if self.chk_open_dungeon.isChecked() else 0)
            sf.set_int("MarketOpen", 1 if self.chk_open_market.isChecked() else 0)
            sf.set_int("GoOutOpen", 1 if self.chk_open_goout.isChecked() else 0)

            if self.chk_sync_week_start.isChecked():
                sf.set_int("money_week_start", self.sp_money.value())
                sf.set_int("fans_number_week_start", self.sp_fans.value())
                sf.set_int("store_fame_week_start", self.sp_fame.value())
                sf.set_int("warehouse_size_week_start", self.sp_wh_size.value())

            for r in range(self.tbl_chars.rowCount()):
                name = self.tbl_chars.item(r, 0).text()
                love = self.tbl_chars.cellWidget(r, 2).value()
                sub = self.tbl_chars.cellWidget(r, 3).value()
                cb = self.tbl_chars.cellWidget(r, 4).findChild(QCheckBox)
                sf.set_character(name, love, sub, bool(cb.isChecked()) if cb else False)

            for it in self._item_rows_cache:
                sf.set_item(
                    slot=int(it["slot"]),
                    owned=bool(it["owned"]),
                    count=int(it["count"]),
                    onsale=bool(it["onsale"]),
                )

            for k, sp in self._sale_spins.items():
                sf.set_sale_index(k, sp.value())
            for k, cb in self._dungeon_checks.items():
                sf.set_dungeon(k, 1 if cb.isChecked() else 0)

        def _save_current_slot(self) -> None:
            if self.current_slot is None:
                return
            self._poll_process()
            if self.env.process.running:
                QMessageBox.warning(self, "已锁写", "检测到 Bunny eShop.exe 正在运行，请先完全退出游戏后再写回存档。")
                return
            try:
                rec = self.backup_mgr.backup_files(
                    [self.current_slot.path],
                    reason=f"写回前自动备份 {os.path.basename(self.current_slot.path)}",
                    game_build=self.env.build_id,
                    base_dir=os.path.dirname(self.current_slot.path),
                )
                self._collect_slot_ui_into_save(self.current_slot)
                self.current_slot.save()
                self._refresh_backups_table()
                self.statusBar().showMessage(f"写回成功并完成二次校验！备份目录：{rec.backup_dir}")
                QMessageBox.information(
                    self,
                    "写回成功",
                    f"已成功备份并写回存档：\n{self.current_slot.path}\n\n"
                    f"SHA256 备份位置：\n{rec.backup_dir}",
                )
            except Exception as exc:
                QMessageBox.critical(self, "写回失败", f"写回未完成（原存档已保留备份）：\n{exc}\n\n{traceback.format_exc()}")

        # -------------------- Global 逻辑 -------------------- #
        def _load_global_save(self, silent: bool = False) -> None:
            path = self.env.global_save.path if self.env.global_save else os.path.join(self.env.save_dir, "global.nvlsav")
            if not os.path.isfile(path):
                if not silent:
                    QMessageBox.information(self, "未找到", f"未找到 global.nvlsav：\n{path}")
                return
            self._load_global_path(path, silent=silent)

        def _browse_global_file(self) -> None:
            start = self.env.save_dir if os.path.isdir(self.env.save_dir) else os.path.expanduser("~")
            path, _ = QFileDialog.getOpenFileName(self, "选择 global.nvlsav", start, "Global Save (*.nvlsav)")
            if path:
                self._load_global_path(path, silent=False)

        def _load_global_path(self, path: str, silent: bool = False) -> None:
            try:
                gs = ns.GlobalSaveFile.load(path)
                self.current_global = gs
                spd = gs.sf.get("autoModeSpeed")
                self.sp_auto_speed.setValue(float(spd.value) if spd and spd.tag == ns.TAG_FLOAT else 50.0)
                lang = gs.sf.get("language")
                self.cb_lang.setCurrentText(str(lang.value) if lang and lang.tag == ns.TAG_STR and lang.value else "schinese")
                jk = gs.sf.get("use_joykey")
                self.chk_joykey.setChecked(bool(jk.value) if jk and jk.tag == ns.TAG_BOOL else True)

                self._render_cg_table()
                self._render_ach_table()
                cgs = gs.get_cglist()
                achs = gs.get_achievements()
                self.lbl_global_stat.setText(
                    f"已载入: {os.path.basename(path)}  |  CG: {sum(cgs.values())}/{len(cgs)}  |  "
                    f"成就: {sum(achs)}/{len(achs)}"
                )
                self._update_proc_badge()
            except Exception as exc:
                if not silent:
                    QMessageBox.critical(self, "载入失败", f"无法解析 global.nvlsav：\n{exc}")

        def _render_cg_table(self) -> None:
            if self.current_global is None:
                return
            kw = self.ed_cg_search.text().strip().lower()
            cgs = [(k, v) for k, v in self.current_global.get_cglist().items() if not kw or kw in k.lower()]
            self.tbl_cg.setRowCount(len(cgs))
            for r, (k, v) in enumerate(cgs):
                it_k = QTableWidgetItem(k)
                it_k.setFlags(it_k.flags() & ~Qt.ItemIsEditable)
                cb = QCheckBox()
                cb.setChecked(bool(v))
                cb.stateChanged.connect(lambda st, ck=k: self.current_global.set_cg(ck, st == Qt.Checked))
                self.tbl_cg.setItem(r, 0, it_k)
                self.tbl_cg.setCellWidget(r, 1, self._center_widget(cb))

        def _render_ach_table(self) -> None:
            if self.current_global is None:
                return
            achs = self.current_global.get_achievements()
            self.lbl_ach_cnt.setText(f"已解锁: {sum(achs)} / {len(achs)}")
            self.tbl_ach.setRowCount(len(achs))
            for r, unlocked in enumerate(achs):
                it_k = QTableWidgetItem(f"成就 #{r:02d}")
                it_k.setFlags(it_k.flags() & ~Qt.ItemIsEditable)
                cb = QCheckBox()
                cb.setChecked(bool(unlocked))
                cb.stateChanged.connect(lambda st, idx=r: self._on_ach_toggled(idx, st == Qt.Checked))
                self.tbl_ach.setItem(r, 0, it_k)
                self.tbl_ach.setCellWidget(r, 1, self._center_widget(cb))

        def _on_ach_toggled(self, idx: int, val: bool) -> None:
            if self.current_global is None:
                return
            self.current_global.set_achievement(idx, val)
            achs = self.current_global.get_achievements()
            self.lbl_ach_cnt.setText(f"已解锁: {sum(achs)} / {len(achs)}")

        def _unlock_all_known_cgs(self) -> None:
            if self.current_global is None:
                return
            for k in list(self.current_global.get_cglist().keys()):
                self.current_global.set_cg(k, True)
            self._render_cg_table()

        def _set_all_achievements(self, val: bool) -> None:
            if self.current_global is None:
                return
            for i in range(len(self.current_global.get_achievements())):
                self.current_global.set_achievement(i, val)
            self._render_ach_table()

        def _save_global_save(self) -> None:
            if self.current_global is None:
                return
            self._poll_process()
            if self.env.process.running:
                QMessageBox.warning(self, "已锁写", "检测到 Bunny eShop.exe 正在运行，请先退出游戏再写回 global.nvlsav。")
                return
            try:
                rec = self.backup_mgr.backup_files(
                    [self.current_global.path],
                    reason="写回前自动备份 global.nvlsav",
                    game_build=self.env.build_id,
                    base_dir=os.path.dirname(self.current_global.path),
                )
                self.current_global.sf["autoModeSpeed"] = ns.NvlValue.from_float(self.sp_auto_speed.value())
                self.current_global.sf["language"] = ns.NvlValue.from_str(self.cb_lang.currentText().strip() or "schinese")
                self.current_global.sf["use_joykey"] = ns.NvlValue.from_bool(self.chk_joykey.isChecked())
                self.current_global.save()
                self._refresh_backups_table()
                cgs = self.current_global.get_cglist()
                achs = self.current_global.get_achievements()
                self.lbl_global_stat.setText(
                    f"已写回: {os.path.basename(self.current_global.path)}  |  CG: {sum(cgs.values())}/{len(cgs)}  |  "
                    f"成就: {sum(achs)}/{len(achs)}"
                )
                QMessageBox.information(
                    self,
                    "写回成功",
                    f"global.nvlsav 已安全写回并完成重解析校验。\n\n备份位置：\n{rec.backup_dir}",
                )
            except Exception as exc:
                QMessageBox.critical(self, "写回失败", f"global.nvlsav 写回失败：\n{exc}")

        # -------------------- 备份表 -------------------- #
        def _backup_all_now(self) -> None:
            if not os.path.isdir(self.env.save_dir):
                QMessageBox.warning(self, "提示", f"存档目录不存在：\n{self.env.save_dir}")
                return
            try:
                rec = self.backup_mgr.backup_directory(self.env.save_dir, reason="手动整目录备份", game_build=self.env.build_id)
                self._refresh_backups_table()
                QMessageBox.information(
                    self,
                    "备份成功",
                    f"已备份 {len(rec.files)} 个文件（{rec.total_size // 1024} KB）\n路径：{rec.backup_dir}",
                )
            except Exception as exc:
                QMessageBox.critical(self, "备份失败", str(exc))

        def _refresh_backups_table(self) -> None:
            self._backup_records = self.backup_mgr.list_backups()
            self.tbl_backups.setRowCount(len(self._backup_records))
            for r, rec in enumerate(self._backup_records):
                self.tbl_backups.setItem(r, 0, QTableWidgetItem(rec.timestamp))
                self.tbl_backups.setItem(r, 1, QTableWidgetItem(rec.reason))
                self.tbl_backups.setItem(r, 2, QTableWidgetItem(str(len(rec.files))))
                self.tbl_backups.setItem(r, 3, QTableWidgetItem(f"{rec.total_size / 1024:.1f}"))
                self.tbl_backups.setItem(r, 4, QTableWidgetItem("待校验"))

        def _verify_selected_backup(self) -> None:
            row = self.tbl_backups.currentRow()
            if row < 0 or row >= len(self._backup_records):
                return
            rec = self._backup_records[row]
            ok = self.backup_mgr.verify_backup(rec)
            self.tbl_backups.setItem(row, 4, QTableWidgetItem("✓ SHA256 一致" if ok else "✗ 损坏"))
            QMessageBox.information(self, "校验结果", f"备份 {rec.timestamp}：" + ("全部文件 SHA256 校验通过！" if ok else "存在缺失或损坏文件！"))

        def _restore_selected_backup(self) -> None:
            self._poll_process()
            if self.env.process.running:
                QMessageBox.warning(self, "已锁写", "游戏运行中无法还原存档，请先退出游戏。")
                return
            row = self.tbl_backups.currentRow()
            if row < 0 or row >= len(self._backup_records):
                return
            rec = self._backup_records[row]
            ans = QMessageBox.question(
                self,
                "确认还原",
                f"确定将备份 {rec.timestamp}（{len(rec.files)} 个文件）还原到原位置吗？",
            )
            if ans != QMessageBox.Yes:
                return
            try:
                restored = self.backup_mgr.restore_backup(rec)
                self._refresh_saves_list()
                QMessageBox.information(self, "还原成功", f"已还原 {len(restored)} 个文件并通过 SHA256 复核。")
            except Exception as exc:
                QMessageBox.critical(self, "还原失败", str(exc))

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(DARK_QSS)
    win = TrainerWindow()
    win.show()
    # 支持无头离屏自动化烟测（环境变量 BUNNY_TRAINER_SMOKE_QUIT=1）
    if os.environ.get("BUNNY_TRAINER_SMOKE_QUIT") == "1":
        for i in range(win.tabs.count()):
            win.tabs.setCurrentIndex(i)
            app.processEvents()
        win.close()
        return 0
    return app.exec_()


def main() -> int:
    parser = argparse.ArgumentParser(description=f"{APP_NAME} v{APP_VERSION}")
    parser.add_argument("--self-check", action="store_true", help="运行非 GUI 自检并输出 JSON")
    parser.add_argument("--probe", action="store_true", help="只读探测本机环境与存档")
    parser.add_argument("--backup-saves", action="store_true", help="整目录 SHA256 备份存档")
    args = parser.parse_args()

    if args.self_check:
        return run_self_check()
    if args.probe:
        return run_probe()
    if args.backup_saves:
        return run_backup_saves()
    return launch_gui()


if __name__ == "__main__":
    raise SystemExit(main())
