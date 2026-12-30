# -*- coding: utf-8 -*-
"""《小白兔电商》修改器离线确定性自检套件（严禁改动用户真实存档，全在 D:\\Temp 隔离副本运行）."""
from __future__ import annotations

import bz2
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src import backup_mgr as bm
from src import nvlsav as ns

REAL_SAVE_DIR = r"C:\Users\Administrator\AppData\LocalLow\NavilaSoftware\Bunny eShop\SaveData"


def _copy_real_to(dst_dir: str) -> bool:
    if not os.path.isdir(REAL_SAVE_DIR):
        return False
    for fn in os.listdir(REAL_SAVE_DIR):
        if fn.lower().endswith(".nvlsav"):
            shutil.copy2(os.path.join(REAL_SAVE_DIR, fn), os.path.join(dst_dir, fn))
    return True


def main() -> int:
    os.makedirs(r"D:\Temp", exist_ok=True)
    passed = 0
    total = 8

    with tempfile.TemporaryDirectory(prefix="bunny_selftest_", dir=r"D:\Temp") as tmp:
        has_real = _copy_real_to(tmp)
        print(f"[INFO] 隔离测试目录: {tmp} | 包含真实存档副本: {has_real}")

        # 1. 全部 7 份真实槽位存档位精确无损往返
        slot_files = sorted(f for f in os.listdir(tmp) if f.endswith(".nvlsav") and f != "global.nvlsav")
        if has_real and slot_files:
            for fn in slot_files:
                p = os.path.join(tmp, fn)
                sf = ns.SlotSaveFile.load(p)
                sec1_re = ns.serialize_nvl_value(sf.f_root)
                assert sec1_re == sf.raw_sec1_bytes, f"{fn} sec[1] 未位精确还原"
                out_bytes = sf.to_bytes()
                sf2 = ns.SlotSaveFile.from_bytes(out_bytes)
                assert ns.serialize_nvl_value(sf2.f_root) == sf.raw_sec1_bytes, f"{fn} 二次往返不一致"
            print(f"[PASS] 1/8 全部 {len(slot_files)} 份真实槽位存档位精确无损往返")
        else:
            sf = ns.create_demo_slot_save(0)
            assert ns.serialize_nvl_value(sf.f_root) == sf.raw_sec1_bytes
            print("[PASS] 1/8 演示槽位存档位精确无损往返（未检测到真实存档）")
        passed += 1

        # 2. global.nvlsav 位精确无损往返
        gp = os.path.join(tmp, "global.nvlsav")
        if has_real and os.path.isfile(gp):
            gs = ns.GlobalSaveFile.load(gp)
            assert ns.serialize_nvl_value(gs.sf_root) == gs.raw_sec0_bytes
            gs2 = ns.GlobalSaveFile.from_bytes(gs.to_bytes())
            assert gs2.starts == gs.starts and gs2.ends == gs.ends
            assert ns.serialize_nvl_value(gs2.sf_root) == gs.raw_sec0_bytes
            print("[PASS] 2/8 真实 global.nvlsav 位精确无损往返")
        else:
            gs = ns.create_demo_global_save()
            assert ns.serialize_nvl_value(gs.sf_root) == gs.raw_sec0_bytes
            print("[PASS] 2/8 演示 global.nvlsav 位精确无损往返")
        passed += 1

        # 3. 槽位定长修改（资金/粉丝/声誉/行动力/好感/热度）
        target_slot = os.path.join(tmp, slot_files[0]) if slot_files else os.path.join(tmp, "demo0.nvlsav")
        if not os.path.isfile(target_slot):
            ns.create_demo_slot_save(0).save(target_slot)
        sf = ns.SlotSaveFile.load(target_slot)
        orig_len_sec1 = len(sf.raw_sec1_bytes)
        sf.set_int("money", 88888888)
        sf.set_int("fans_number", 123456)
        sf.set_int("store_fame", 9999)
        sf.set_int("actionpoint", 999)
        sf.set_int("actionpoint_max", 999)
        sf.set_character("兔牙", 100, 5, True)
        sf.set_sale_index("type1", 100)
        sf.set_dungeon("map5", 1)
        sf.save(target_slot)
        sf2 = ns.SlotSaveFile.load(target_slot)
        assert sf2.get_int("money") == 88888888
        assert sf2.get_int("fans_number") == 123456
        assert sf2.get_int("store_fame") == 9999
        assert sf2.get_int("actionpoint") == 999
        assert sf2.get_sale_index()["type1"] == 100
        assert sf2.get_dungeon()["map5"] == 1
        chars = {c["name"]: c for c in sf2.get_characters()}
        assert chars["兔牙"]["love"] == 100 and chars["兔牙"]["subtask"] == 5 and chars["兔牙"]["partner"] is True
        assert len(sf2.raw_sec1_bytes) == orig_len_sec1, "定长修改不应改变 sec1 长度"
        print("[PASS] 3/8 槽位定长修改 + 写后重解析校验")
        passed += 1

        # 4. 槽位变长修改（新增 myitem 条目 + 修改更长字符串 + sec2..16 字节逐字节保真）
        old_starts = list(sf2.starts)
        old_ends = list(sf2.ends)
        old_sec2 = bytes(sf2.buf1[old_starts[2] : old_ends[2]])
        old_sec6 = bytes(sf2.buf1[old_starts[6] : old_ends[6]]) if len(old_starts) > 6 else b""
        sf2.set_item(50, True, 777, True)
        sf2.set_item(51, True, 666, False)
        sf2.set_str("taskhint", "变长字符串自检：确保所有后续区段按 delta 平移且内容无损！")
        sf2.save(target_slot)
        sf3 = ns.SlotSaveFile.load(target_slot)
        delta = (sf3.ends[1] - sf3.starts[1]) - (old_ends[1] - old_starts[1])
        assert delta > 0, f"变长 delta 应大于 0，实际 {delta}"
        assert sf3.starts[2] == old_starts[2] + delta
        assert sf3.ends[2] == old_ends[2] + delta
        assert bytes(sf3.buf1[sf3.starts[2] : sf3.ends[2]]) == old_sec2, "sec[2] 平移后字节不一致！"
        if len(old_starts) > 6:
            assert bytes(sf3.buf1[sf3.starts[6] : sf3.ends[6]]) == old_sec6, "sec[6] 平移后字节不一致！"
        items3 = {it["slot"]: it for it in sf3.get_items() if it["owned"]}
        assert items3[50]["count"] == 777 and items3[50]["onsale"] is True
        assert items3[51]["count"] == 666 and items3[51]["onsale"] is False
        print(f"[PASS] 4/8 槽位变长修改（delta=+{delta}B）+ starts/ends 与后续区段逐字节保真校验")
        passed += 1

        # 5. global.nvlsav 变长修改（新增 CG + 解锁成就 + sec1..3 逐字节保真）
        target_g = gp if os.path.isfile(gp) else os.path.join(tmp, "demo_global.nvlsav")
        if not os.path.isfile(target_g):
            ns.create_demo_global_save().save(target_g)
        gs = ns.GlobalSaveFile.load(target_g)
        old_g_starts = list(gs.starts)
        old_g_ends = list(gs.ends)
        old_g_sec1 = bytes(gs.g_buf[old_g_starts[1] : old_g_ends[1]])
        old_g_sec2 = bytes(gs.g_buf[old_g_starts[2] : old_g_ends[2]])
        gs.set_cg("CG_selftest_added_001", True)
        gs.set_end("END_selftest_001", True)
        gs.set_achievement(55, True)
        gs.save(target_g)
        gs2 = ns.GlobalSaveFile.load(target_g)
        g_delta = (gs2.ends[0] - gs2.starts[0]) - (old_g_ends[0] - old_g_starts[0])
        assert g_delta > 0
        assert gs2.starts[1] == old_g_starts[1] + g_delta
        assert bytes(gs2.g_buf[gs2.starts[1] : gs2.ends[1]]) == old_g_sec1, "global sec[1] 平移损坏"
        assert bytes(gs2.g_buf[gs2.starts[2] : gs2.ends[2]]) == old_g_sec2, "global sec[2] 平移损坏"
        assert gs2.get_cglist()["CG_selftest_added_001"] is True
        assert gs2.get_endlist()["END_selftest_001"] is True
        assert gs2.get_achievements()[55] is True
        print(f"[PASS] 5/8 global.nvlsav 变长修改（delta=+{g_delta}B）+ Wire List<int> 与后续区段逐字节保真")
        passed += 1

        # 6. SHA256 隔离备份 + 篡改检测 + 还原复核
        mgr = bm.BackupManager(root=os.path.join(tmp, "backups"))
        rec = mgr.backup_files([target_slot, target_g], reason="selftest", base_dir=tmp)
        assert mgr.verify_backup(rec) is True
        orig_sha = bm.sha256_file(target_slot)
        with open(target_slot, "ab") as fp:
            fp.write(b"CORRUPT")
        assert bm.sha256_file(target_slot) != orig_sha
        mgr.restore_backup(rec)
        assert bm.sha256_file(target_slot) == orig_sha
        # 验证备份本身篡改能被检测
        b_copy = os.path.join(rec.backup_dir, os.path.basename(target_slot))
        with open(b_copy, "ab") as fp:
            fp.write(b"TAMPER")
        assert mgr.verify_backup(rec) is False
        print("[PASS] 6/8 SHA256 隔离备份 + 篡改检测 + 还原逐字节校验")
        passed += 1

        # 7. 异常损坏文件拒绝解析防御
        bad_raised = 0
        for bad in (b"", b"NOTNVLSAV" * 10, ns.SLOT_MAGIC + b"\x00" * 30):
            try:
                ns.SlotSaveFile.from_bytes(bad)
            except Exception:
                bad_raised += 1
        assert bad_raised == 3
        try:
            ns.GlobalSaveFile.from_bytes(b"\x02INVALID")
            raise AssertionError("应拒绝损坏 global.nvlsav")
        except ValueError:
            pass
        print("[PASS] 7/8 异常损坏文件防御拒绝加载")
        passed += 1

        # 8. 合成存档端到端创建-修改-写回烟测
        demo = ns.create_demo_slot_save(3)
        dp = os.path.join(tmp, "synth_3.nvlsav")
        demo.save(dp)
        demo2 = ns.SlotSaveFile.load(dp)
        assert demo2.summary()["slot"] == 3
        assert demo2.summary()["owned_items"] == 3
        demo_g = ns.create_demo_global_save()
        dgp = os.path.join(tmp, "synth_global.nvlsav")
        demo_g.save(dgp)
        demo_g2 = ns.GlobalSaveFile.load(dgp)
        assert demo_g2.get_achievements()[0] is True
        print("[PASS] 8/8 合成演示存档端到端往返校验")
        passed += 1

    print(f"\n=== SELFTEST SUMMARY: {passed}/{total} PASS ===")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
