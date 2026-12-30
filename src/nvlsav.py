# -*- coding: utf-8 -*-
"""NVLMaker 存档（*.nvlsav 与 global.nvlsav）位精确无损二进制解析、修改与写回引擎.

已实测验证（《小白兔电商》Steam AppID 1111460, buildid 20258508）：
- 槽位存档 `*.nvlsav`：
  24 字节文件头（魔数 0a00ff7f + slot:int32 + flag:01 + DateTime.ToBinary():int64 +
  bzip2标志:02 + 0200 + decompressed_len:uint32）+ BZip2 流。
  解压后结构：
    0x80 + buf1_len:uint32 (262144) + buf1[buf1_len]
    0x80 + n_sec:uint32 (17) + starts[n_sec]:uint32[]
    0x80 + n_sec:uint32 (17) + ends[n_sec]:uint32[]
    0x80 + buf2_len:uint32 (262656) + buf2[buf2_len]
    tail (26B, 对话回看索引)
  其中 `sec[1]` (`buf1[starts[1]:ends[1]]`) 为核心游戏变量表 `f`（NVLMaker 变体编码）。

- 全局存档 `global.nvlsav`：
  1 字节版本头 (0x02) + BZip2 流。
  解压后结构：
    header（至 `\\x09\\x00\\x00\\x04\\x00` 结束，含 `NVLMaker.CacheableSerializer` 声明）
    g_buf[262144]
    g_tail（139B，含两个 Wire 编码的 `List<Int32>`：`g_starts[4]` 与 `g_ends[4]`）
  其中 `sec[0]` (`g_buf[g_starts[0]:g_ends[0]]`) 为全局系统变量表 `sf`。

安全特性：
- 完整保留每个值的原始类型标签（0..6）、字典键顺序、float 原始 4 字节（未改时零漂移）；
- 当 `sec[1]` 或 `global` `sec[0]` 变长时，按 `delta` 平移后续有效区段并同步更新所有 `starts`/`ends`；
- 写回前原子写临时文件并立即二次重解析验证（round-trip verification），失败不覆盖原文件。
"""
from __future__ import annotations

import bz2
import datetime
import os
import struct
from collections import OrderedDict
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple


TAG_NULL = 0
TAG_INT = 1
TAG_BOOL = 2
TAG_FLOAT = 3
TAG_STR = 4
TAG_LIST = 5
TAG_DICT = 6


@dataclass
class NvlValue:
    """保真存储 NVLMaker 变体节点（含原始标签与未修改的 float 原始字节）."""

    tag: int
    value: Any
    raw_float: Optional[bytes] = None

    def to_python(self) -> Any:
        if self.tag == TAG_NULL:
            return None
        if self.tag in (TAG_INT, TAG_BOOL, TAG_FLOAT, TAG_STR):
            return self.value
        if self.tag == TAG_LIST:
            return [el.to_python() for el in self.value]
        if self.tag == TAG_DICT:
            return OrderedDict((k, v.to_python()) for k, v in self.value.items())
        raise ValueError(f"未知标签: {self.tag}")

    @staticmethod
    def null() -> "NvlValue":
        return NvlValue(TAG_NULL, None)

    @staticmethod
    def from_int(v: int) -> "NvlValue":
        iv = int(v)
        if not (-2147483648 <= iv <= 2147483647):
            raise ValueError(f"int32 越界: {iv}")
        return NvlValue(TAG_INT, iv)

    @staticmethod
    def from_bool(v: bool) -> "NvlValue":
        return NvlValue(TAG_BOOL, bool(v))

    @staticmethod
    def from_float(v: float) -> "NvlValue":
        fv = float(v)
        return NvlValue(TAG_FLOAT, fv, raw_float=struct.pack("<f", fv))

    @staticmethod
    def from_str(v: Optional[str]) -> "NvlValue":
        return NvlValue(TAG_STR, v)

    @staticmethod
    def from_list(items: List["NvlValue"]) -> "NvlValue":
        return NvlValue(TAG_LIST, list(items))

    @staticmethod
    def from_dict(mapping: "OrderedDict[Optional[str], NvlValue]") -> "NvlValue":
        return NvlValue(TAG_DICT, OrderedDict(mapping))


def _read_7bit_int(buf: bytes, pos: int) -> Tuple[int, int]:
    val = 0
    shift = 0
    length = len(buf)
    while True:
        if pos >= length:
            raise ValueError(f"读取 7-bit 整数越界: pos={pos}")
        byte = buf[pos]
        pos += 1
        val |= (byte & 0x7F) << shift
        if not (byte & 0x80):
            return val, pos
        shift += 7
        if shift > 35:
            raise ValueError(f"非法 7-bit 整数编码: pos={pos}")


def _write_7bit_int(out: bytearray, val: int) -> None:
    if val < 0:
        raise ValueError(f"7-bit 整数不能为负: {val}")
    while val >= 0x80:
        out.append((val & 0x7F) | 0x80)
        val >>= 7
    out.append(val)


def _read_nvl_str(buf: bytes, pos: int) -> Tuple[Optional[str], int]:
    n, pos = _read_7bit_int(buf, pos)
    if n == 0:
        return None, pos
    ln = n - 1
    if pos + ln > len(buf):
        raise ValueError(f"字符串长度越界: pos={pos}, ln={ln}")
    s = buf[pos : pos + ln].decode("utf-8")
    return s, pos + ln


def _write_nvl_str(out: bytearray, s: Optional[str]) -> None:
    if s is None:
        out.append(0)
        return
    raw = s.encode("utf-8")
    _write_7bit_int(out, len(raw) + 1)
    out.extend(raw)


def decode_nvl_value(buf: bytes, pos: int) -> Tuple[NvlValue, int]:
    if pos >= len(buf):
        raise ValueError(f"解码越界: pos={pos}")
    tag = buf[pos]
    pos += 1
    if tag == TAG_NULL:
        return NvlValue(TAG_NULL, None), pos
    if tag == TAG_INT:
        if pos + 4 > len(buf):
            raise ValueError(f"int32 越界: pos={pos}")
        v, = struct.unpack_from("<i", buf, pos)
        return NvlValue(TAG_INT, v), pos + 4
    if tag == TAG_BOOL:
        if pos + 1 > len(buf):
            raise ValueError(f"bool 越界: pos={pos}")
        return NvlValue(TAG_BOOL, buf[pos] != 0), pos + 1
    if tag == TAG_FLOAT:
        if pos + 4 > len(buf):
            raise ValueError(f"float32 越界: pos={pos}")
        raw = bytes(buf[pos : pos + 4])
        v, = struct.unpack("<f", raw)
        return NvlValue(TAG_FLOAT, v, raw_float=raw), pos + 4
    if tag == TAG_STR:
        s, pos = _read_nvl_str(buf, pos)
        return NvlValue(TAG_STR, s), pos
    if tag == TAG_LIST:
        if pos + 4 > len(buf):
            raise ValueError(f"list 长度越界: pos={pos}")
        cnt, = struct.unpack_from("<I", buf, pos)
        pos += 4
        arr: List[NvlValue] = []
        for _ in range(cnt):
            el, pos = decode_nvl_value(buf, pos)
            arr.append(el)
        return NvlValue(TAG_LIST, arr), pos
    if tag == TAG_DICT:
        if pos + 4 > len(buf):
            raise ValueError(f"dict 长度越界: pos={pos}")
        cnt, = struct.unpack_from("<I", buf, pos)
        pos += 4
        d: "OrderedDict[Optional[str], NvlValue]" = OrderedDict()
        for _ in range(cnt):
            k, pos = _read_nvl_str(buf, pos)
            v, pos = decode_nvl_value(buf, pos)
            d[k] = v
        return NvlValue(TAG_DICT, d), pos
    raise ValueError(f"未知 NVLMaker 变体标签 {tag} @ 0x{pos - 1:x}")


def encode_nvl_value(out: bytearray, node: NvlValue) -> None:
    tag = node.tag
    if tag == TAG_NULL:
        out.append(TAG_NULL)
    elif tag == TAG_INT:
        out.append(TAG_INT)
        out.extend(struct.pack("<i", int(node.value)))
    elif tag == TAG_BOOL:
        out.append(TAG_BOOL)
        out.append(1 if node.value else 0)
    elif tag == TAG_FLOAT:
        out.append(TAG_FLOAT)
        if node.raw_float is not None and len(node.raw_float) == 4:
            out.extend(node.raw_float)
        else:
            out.extend(struct.pack("<f", float(node.value)))
    elif tag == TAG_STR:
        out.append(TAG_STR)
        _write_nvl_str(out, node.value)
    elif tag == TAG_LIST:
        out.append(TAG_LIST)
        arr: List[NvlValue] = node.value
        out.extend(struct.pack("<I", len(arr)))
        for el in arr:
            encode_nvl_value(out, el)
    elif tag == TAG_DICT:
        out.append(TAG_DICT)
        d: OrderedDict = node.value
        out.extend(struct.pack("<I", len(d)))
        for k, v in d.items():
            _write_nvl_str(out, k)
            encode_nvl_value(out, v)
    else:
        raise ValueError(f"未知编码标签: {tag}")


def serialize_nvl_value(node: NvlValue) -> bytes:
    buf = bytearray()
    encode_nvl_value(buf, node)
    return bytes(buf)


def dotnet_ticks_to_datetime(binary_val: int) -> Optional[datetime.datetime]:
    try:
        ticks = binary_val & 0x3FFFFFFFFFFFFFFF
        if ticks <= 0:
            return None
        us = ticks // 10
        base = datetime.datetime(1, 1, 1)
        return base + datetime.timedelta(microseconds=us)
    except (OverflowError, ValueError):
        return None


def datetime_to_dotnet_binary(dt: datetime.datetime) -> int:
    base = datetime.datetime(1, 1, 1)
    delta = dt - base
    return (delta.days * 86400 + delta.seconds) * 10_000_000 + delta.microseconds * 10


SLOT_MAGIC = b"\x0a\x00\xff\x7f"
SLOT_HEADER_LEN = 24


class SlotSaveFile:
    """《小白兔电商》槽位存档（0.nvlsav ~ N.nvlsav）读写对象."""

    def __init__(self) -> None:
        self.path: str = ""
        self.header_prefix: bytes = SLOT_MAGIC
        self.slot_index: int = 0
        self.header_flag1: int = 1
        self.timestamp_binary: int = 0
        self.compress_flag: int = 2
        self.header_flags2: bytes = b"\x02\x00"
        self.decompressed_len: int = 0

        self.buf1: bytearray = bytearray()
        self.buf1_capacity: int = 262144
        self.starts: List[int] = []
        self.ends: List[int] = []
        self.buf2: bytes = b""
        self.tail: bytes = b""

        self.f_root: NvlValue = NvlValue.from_dict(OrderedDict())
        self.raw_sec1_bytes: bytes = b""

    @property
    def f(self) -> "OrderedDict[Optional[str], NvlValue]":
        if self.f_root.tag != TAG_DICT:
            raise ValueError("f 根节点不是字典")
        return self.f_root.value

    @property
    def saved_at(self) -> Optional[datetime.datetime]:
        return dotnet_ticks_to_datetime(self.timestamp_binary)

    @classmethod
    def load(cls, path: str) -> "SlotSaveFile":
        with open(path, "rb") as fp:
            raw = fp.read()
        obj = cls.from_bytes(raw)
        obj.path = os.path.abspath(path)
        return obj

    @classmethod
    def from_bytes(cls, raw: bytes) -> "SlotSaveFile":
        if len(raw) < SLOT_HEADER_LEN + 10:
            raise ValueError(f"槽位存档过短: {len(raw)} 字节")
        if raw[:4] != SLOT_MAGIC:
            raise ValueError(f"槽位存档魔数不匹配: {raw[:4].hex()} (期望 {SLOT_MAGIC.hex()})")
        if raw[17] != 0x02 or raw[24:27] != b"BZh":
            raise ValueError("槽位存档压缩头不是标准 BZip2 (BZh)")

        obj = cls()
        obj.header_prefix = raw[:4]
        obj.slot_index, = struct.unpack_from("<i", raw, 4)
        obj.header_flag1 = raw[8]
        obj.timestamp_binary, = struct.unpack_from("<q", raw, 9)
        obj.compress_flag = raw[17]
        obj.header_flags2 = raw[18:20]
        obj.decompressed_len, = struct.unpack_from("<I", raw, 20)

        dec = bz2.decompress(raw[SLOT_HEADER_LEN:])
        if len(dec) != obj.decompressed_len:
            raise ValueError(f"解压长度不一致: 实际 {len(dec)} != 文件头声明 {obj.decompressed_len}")

        pos = 0
        if dec[pos] != 0x80:
            raise ValueError(f"buf1 起始标记异常: 0x{dec[pos]:02x}")
        pos += 1
        buf1_len, = struct.unpack_from("<I", dec, pos)
        pos += 4
        if pos + buf1_len > len(dec):
            raise ValueError(f"buf1 越界: {buf1_len}")
        obj.buf1_capacity = buf1_len
        obj.buf1 = bytearray(dec[pos : pos + buf1_len])
        pos += buf1_len

        if dec[pos] != 0x80:
            raise ValueError(f"starts 起始标记异常: 0x{dec[pos]:02x}")
        pos += 1
        n1, = struct.unpack_from("<I", dec, pos)
        pos += 4
        if n1 < 2 or pos + 4 * n1 > len(dec):
            raise ValueError(f"starts 数量异常: {n1}")
        obj.starts = list(struct.unpack_from(f"<{n1}I", dec, pos))
        pos += 4 * n1

        if dec[pos] != 0x80:
            raise ValueError(f"ends 起始标记异常: 0x{dec[pos]:02x}")
        pos += 1
        n2, = struct.unpack_from("<I", dec, pos)
        pos += 4
        if n2 != n1 or pos + 4 * n2 > len(dec):
            raise ValueError(f"ends 数量异常: {n2} != {n1}")
        obj.ends = list(struct.unpack_from(f"<{n2}I", dec, pos))
        pos += 4 * n2

        if dec[pos] != 0x80:
            raise ValueError(f"buf2 起始标记异常: 0x{dec[pos]:02x}")
        pos += 1
        buf2_len, = struct.unpack_from("<I", dec, pos)
        pos += 4
        if pos + buf2_len > len(dec):
            raise ValueError(f"buf2 越界: {buf2_len}")
        obj.buf2 = bytes(dec[pos : pos + buf2_len])
        pos += buf2_len
        obj.tail = bytes(dec[pos:])

        s1, e1 = obj.starts[1], obj.ends[1]
        if not (0 <= s1 < e1 <= buf1_len):
            raise ValueError(f"sec[1] 偏移越界: [{s1}..{e1}] / {buf1_len}")
        obj.raw_sec1_bytes = bytes(obj.buf1[s1:e1])
        node, end_off = decode_nvl_value(obj.buf1, s1)
        if end_off != e1:
            raise ValueError(f"sec[1] 解码结束位置不匹配: 0x{end_off:x} != 0x{e1:x}")
        if node.tag != TAG_DICT:
            raise ValueError(f"sec[1] 根类型非字典: tag={node.tag}")
        obj.f_root = node
        return obj

    def to_bytes(self) -> bytes:
        new_sec1 = serialize_nvl_value(self.f_root)
        s1, old_e1 = self.starts[1], self.ends[1]
        delta = len(new_sec1) - (old_e1 - s1)

        new_starts = list(self.starts)
        new_ends = list(self.ends)

        if delta == 0:
            new_buf1 = bytearray(self.buf1)
            new_buf1[s1:old_e1] = new_sec1
        else:
            max_end = max(self.ends)
            if max_end < old_e1 or max_end > len(self.buf1):
                raise ValueError(f"buf1 有效边界异常: max_end={max_end}, old_e1={old_e1}")
            new_max_end = max_end + delta
            cap = self.buf1_capacity
            while new_max_end > cap:
                cap += 262144
            new_buf1 = bytearray(cap)
            new_buf1[0:s1] = self.buf1[0:s1]
            new_buf1[s1 : s1 + len(new_sec1)] = new_sec1
            tail_live = self.buf1[old_e1:max_end]
            new_buf1[old_e1 + delta : max_end + delta] = tail_live

            new_ends[1] = old_e1 + delta
            for k in range(len(new_starts)):
                if k == 1:
                    continue
                if new_starts[k] >= old_e1:
                    new_starts[k] += delta
                if new_ends[k] >= old_e1:
                    new_ends[k] += delta

        dec = bytearray()
        dec.append(0x80)
        dec.extend(struct.pack("<I", len(new_buf1)))
        dec.extend(new_buf1)

        dec.append(0x80)
        dec.extend(struct.pack("<I", len(new_starts)))
        dec.extend(struct.pack(f"<{len(new_starts)}I", *new_starts))

        dec.append(0x80)
        dec.extend(struct.pack("<I", len(new_ends)))
        dec.extend(struct.pack(f"<{len(new_ends)}I", *new_ends))

        dec.append(0x80)
        dec.extend(struct.pack("<I", len(self.buf2)))
        dec.extend(self.buf2)
        dec.extend(self.tail)

        compressed = bz2.compress(bytes(dec), compresslevel=9)
        header = bytearray()
        header.extend(self.header_prefix)
        header.extend(struct.pack("<i", self.slot_index))
        header.append(self.header_flag1)
        header.extend(struct.pack("<q", self.timestamp_binary))
        header.append(self.compress_flag)
        header.extend(self.header_flags2)
        header.extend(struct.pack("<I", len(dec)))
        return bytes(header) + compressed

    def save(self, target_path: Optional[str] = None) -> bytes:
        out_path = os.path.abspath(target_path or self.path)
        if not out_path:
            raise ValueError("未指定保存路径")
        payload = self.to_bytes()
        recheck = SlotSaveFile.from_bytes(payload)
        if len(recheck.f) != len(self.f):
            raise IOError("写前重解析校验失败：键数量不一致")

        tmp_path = out_path + ".tmp"
        with open(tmp_path, "wb") as fp:
            fp.write(payload)
            fp.flush()
            os.fsync(fp.fileno())
        os.replace(tmp_path, out_path)

        disk_recheck = SlotSaveFile.load(out_path)
        if disk_recheck.get_int("money", -1) != self.get_int("money", -1):
            raise IOError("写后磁盘校验失败：money 不一致")

        self.path = out_path
        self.buf1 = disk_recheck.buf1
        self.buf1_capacity = disk_recheck.buf1_capacity
        self.starts = disk_recheck.starts
        self.ends = disk_recheck.ends
        self.decompressed_len = disk_recheck.decompressed_len
        self.raw_sec1_bytes = disk_recheck.raw_sec1_bytes
        return payload

    def get_int(self, key: str, default: int = 0) -> int:
        node = self.f.get(key)
        if node is None or node.tag == TAG_NULL:
            return default
        if node.tag == TAG_INT:
            return int(node.value)
        if node.tag == TAG_BOOL:
            return 1 if node.value else 0
        if node.tag == TAG_FLOAT:
            return int(node.value)
        return default

    def set_int(self, key: str, val: int) -> None:
        self.f[key] = NvlValue.from_int(int(val))

    def get_bool(self, key: str, default: bool = False) -> bool:
        node = self.f.get(key)
        if node is None or node.tag == TAG_NULL:
            return default
        if node.tag == TAG_BOOL:
            return bool(node.value)
        if node.tag == TAG_INT:
            return int(node.value) != 0
        return default

    def set_bool(self, key: str, val: bool) -> None:
        self.f[key] = NvlValue.from_bool(bool(val))

    def get_str(self, key: str, default: str = "") -> str:
        node = self.f.get(key)
        if node is None or node.tag != TAG_STR or node.value is None:
            return default
        return str(node.value)

    def set_str(self, key: str, val: str) -> None:
        self.f[key] = NvlValue.from_str(str(val))

    def get_characters(self) -> List[Dict[str, Any]]:
        res: List[Dict[str, Any]] = []
        cd = self.f.get("CharacterData")
        if cd is None or cd.tag != TAG_DICT:
            return res
        for name, cnode in cd.value.items():
            if cnode.tag != TAG_DICT:
                continue
            d = cnode.value
            res.append(
                {
                    "name": name or "",
                    "love": int(d["love"].value) if "love" in d and d["love"].tag == TAG_INT else 0,
                    "subtask": int(d["subtask"].value) if "subtask" in d and d["subtask"].tag == TAG_INT else 0,
                    "partner": bool(d["partner"].value) if "partner" in d and d["partner"].tag == TAG_BOOL else False,
                }
            )
        return res

    def set_character(self, name: str, love: int, subtask: int, partner: bool) -> None:
        cd = self.f.get("CharacterData")
        if cd is None or cd.tag != TAG_DICT:
            cd = NvlValue.from_dict(OrderedDict())
            self.f["CharacterData"] = cd
        cnode = cd.value.get(name)
        if cnode is None or cnode.tag != TAG_DICT:
            cnode = NvlValue.from_dict(OrderedDict())
            cd.value[name] = cnode
        cnode.value["love"] = NvlValue.from_int(int(love))
        cnode.value["subtask"] = NvlValue.from_int(int(subtask))
        cnode.value["partner"] = NvlValue.from_bool(bool(partner))

    def get_items(self) -> List[Dict[str, Any]]:
        res: List[Dict[str, Any]] = []
        mi = self.f.get("myitem")
        if mi is None or mi.tag != TAG_LIST:
            return res
        for idx, node in enumerate(mi.value):
            if idx == 0:
                continue
            if node.tag == TAG_DICT:
                d = node.value
                res.append(
                    {
                        "slot": idx,
                        "id": int(d["id"].value) if "id" in d and d["id"].tag == TAG_INT else idx,
                        "owned": True,
                        "count": int(d["count"].value) if "count" in d and d["count"].tag == TAG_INT else 0,
                        "onsale": bool(d["onsale"].value) if "onsale" in d and d["onsale"].tag == TAG_BOOL else False,
                        "order_today": int(d["order_today"].value) if "order_today" in d and d["order_today"].tag == TAG_INT else 0,
                        "order_thisweek": int(d["order_thisweek"].value) if "order_thisweek" in d and d["order_thisweek"].tag == TAG_INT else 0,
                        "order_lastweek": int(d["order_lastweek"].value) if "order_lastweek" in d and d["order_lastweek"].tag == TAG_INT else 0,
                        "purchased_number": int(d["purchased_number"].value) if "purchased_number" in d and d["purchased_number"].tag == TAG_INT else 0,
                        "purchased_money": int(d["purchased_money"].value) if "purchased_money" in d and d["purchased_money"].tag == TAG_INT else 0,
                        "index": int(d["index"].value) if "index" in d and d["index"].tag == TAG_INT else (8000 + idx),
                    }
                )
            else:
                res.append(
                    {
                        "slot": idx,
                        "id": idx,
                        "owned": False,
                        "count": 0,
                        "onsale": False,
                        "order_today": 0,
                        "order_thisweek": 0,
                        "order_lastweek": 0,
                        "purchased_number": 0,
                        "purchased_money": 0,
                        "index": 8000 + idx,
                    }
                )
        return res

    def set_item(
        self,
        slot: int,
        owned: bool,
        count: int,
        onsale: bool,
        purchased_number: Optional[int] = None,
    ) -> None:
        mi = self.f.get("myitem")
        if mi is None or mi.tag != TAG_LIST:
            mi = NvlValue.from_list([NvlValue.null() for _ in range(204)])
            self.f["myitem"] = mi
        while len(mi.value) <= slot:
            mi.value.append(NvlValue.null())
        if not owned:
            mi.value[slot] = NvlValue.null()
            return
        cur = mi.value[slot]
        if cur.tag != TAG_DICT:
            max_idx = 8000
            for el in mi.value:
                if el.tag == TAG_DICT and "index" in el.value and el.value["index"].tag == TAG_INT:
                    max_idx = max(max_idx, int(el.value["index"].value))
            d: "OrderedDict[Optional[str], NvlValue]" = OrderedDict(
                [
                    ("id", NvlValue.from_int(slot)),
                    ("count", NvlValue.from_int(max(0, int(count)))),
                    ("onsale", NvlValue.from_bool(bool(onsale))),
                    ("order_today", NvlValue.from_int(0)),
                    ("order_thisweek", NvlValue.from_int(0)),
                    ("order_lastweek", NvlValue.from_int(0)),
                    ("purchased_number", NvlValue.from_int(max(0, int(purchased_number if purchased_number is not None else count)))),
                    ("purchased_money", NvlValue.from_int(0)),
                    ("index", NvlValue.from_int(max_idx + 1)),
                ]
            )
            mi.value[slot] = NvlValue.from_dict(d)
        else:
            cur.value["count"] = NvlValue.from_int(max(0, int(count)))
            cur.value["onsale"] = NvlValue.from_bool(bool(onsale))
            if purchased_number is not None:
                cur.value["purchased_number"] = NvlValue.from_int(max(0, int(purchased_number)))

    def get_sale_index(self) -> "OrderedDict[str, int]":
        res: "OrderedDict[str, int]" = OrderedDict()
        si = self.f.get("sale_index")
        if si is None or si.tag != TAG_DICT:
            return res
        for k, v in si.value.items():
            if k is not None and v.tag == TAG_INT:
                res[k] = int(v.value)
        return res

    def set_sale_index(self, key: str, value: int) -> None:
        si = self.f.get("sale_index")
        if si is None or si.tag != TAG_DICT:
            si = NvlValue.from_dict(OrderedDict())
            self.f["sale_index"] = si
        si.value[key] = NvlValue.from_int(int(value))

    def get_dungeon(self) -> "OrderedDict[str, int]":
        res: "OrderedDict[str, int]" = OrderedDict()
        dg = self.f.get("dungeon")
        if dg is None or dg.tag != TAG_DICT:
            return res
        for k, v in dg.value.items():
            if k is not None and v.tag == TAG_INT:
                res[k] = int(v.value)
        return res

    def set_dungeon(self, key: str, value: int) -> None:
        dg = self.f.get("dungeon")
        if dg is None or dg.tag != TAG_DICT:
            dg = NvlValue.from_dict(OrderedDict())
            self.f["dungeon"] = dg
        dg.value[key] = NvlValue.from_int(int(value))

    def summary(self) -> Dict[str, Any]:
        mi = self.f.get("myitem")
        owned_cnt = 0
        if mi is not None and mi.tag == TAG_LIST:
            owned_cnt = sum(1 for el in mi.value if el.tag == TAG_DICT)
        dt = self.saved_at
        return {
            "slot": self.slot_index,
            "week": self.get_int("Week"),
            "day": self.get_int("Day"),
            "year": self.get_int("Year", 2020),
            "month": self.get_int("Month", 1),
            "date": self.get_int("Date", 1),
            "money": self.get_int("money"),
            "fans": self.get_int("fans_number"),
            "fame": self.get_int("store_fame"),
            "actionpoint": self.get_int("actionpoint"),
            "actionpoint_max": self.get_int("actionpoint_max"),
            "warehouse_size": self.get_int("warehouse_size"),
            "owned_items": owned_cnt,
            "taskhint": self.get_str("taskhint"),
            "saved_at": dt.strftime("%Y-%m-%d %H:%M:%S") if dt else "",
        }


GLOBAL_BUF_MARKER = b"\x09\x00\x00\x04\x00"


class GlobalSaveFile:
    """《小白兔电商》全局存档（global.nvlsav）读写对象."""

    def __init__(self) -> None:
        self.path: str = ""
        self.version_byte: int = 2
        self.header_before_buf: bytes = b""
        self.g_buf: bytearray = bytearray()
        self.g_buf_capacity: int = 262144
        self.g_tail: bytearray = bytearray()

        self.starts_offset_in_tail: int = -1
        self.ends_offset_in_tail: int = -1
        self.starts: List[int] = []
        self.ends: List[int] = []

        self.sf_root: NvlValue = NvlValue.from_dict(OrderedDict())
        self.raw_sec0_bytes: bytes = b""

    @property
    def sf(self) -> "OrderedDict[Optional[str], NvlValue]":
        if self.sf_root.tag != TAG_DICT:
            raise ValueError("sf 根节点不是字典")
        return self.sf_root.value

    @classmethod
    def load(cls, path: str) -> "GlobalSaveFile":
        with open(path, "rb") as fp:
            raw = fp.read()
        obj = cls.from_bytes(raw)
        obj.path = os.path.abspath(path)
        return obj

    @classmethod
    def from_bytes(cls, raw: bytes) -> "GlobalSaveFile":
        if len(raw) < 16 or raw[1:4] != b"BZh":
            raise ValueError("global.nvlsav 不是标准 BZip2 格式")
        obj = cls()
        obj.version_byte = raw[0]
        dec = bz2.decompress(raw[1:])

        marker_idx = dec.find(GLOBAL_BUF_MARKER)
        if marker_idx == -1:
            raise ValueError("global.nvlsav 未找到 CacheableSerializer 缓冲区标记")
        buf_start = marker_idx + len(GLOBAL_BUF_MARKER)
        buf_len, = struct.unpack_from("<I", dec, marker_idx + 1)
        if buf_start + buf_len > len(dec):
            raise ValueError(f"global.nvlsav 缓冲区长度越界: {buf_len}")

        obj.header_before_buf = bytes(dec[: marker_idx + 1])
        obj.g_buf_capacity = buf_len
        obj.g_buf = bytearray(dec[buf_start : buf_start + buf_len])
        obj.g_tail = bytearray(dec[buf_start + buf_len :])

        s_idx = obj.g_tail.find(b"\x04\x00\x00\x00\x08")
        e_idx = obj.g_tail.find(b"\xfe\x01\x00\x04\x00\x00\x00\x08")
        if s_idx == -1 or e_idx == -1:
            raise ValueError("global.nvlsav 尾部未找到 Wire List<Int32> 偏移表")
        obj.starts_offset_in_tail = s_idx + 4
        obj.ends_offset_in_tail = e_idx + 7

        obj.starts = []
        for k in range(4):
            off = obj.starts_offset_in_tail + k * 5
            if obj.g_tail[off] != 0x08:
                raise ValueError(f"global starts[{k}] 标记异常")
            obj.starts.append(struct.unpack_from("<I", obj.g_tail, off + 1)[0])

        obj.ends = []
        for k in range(4):
            off = obj.ends_offset_in_tail + k * 5
            if obj.g_tail[off] != 0x08:
                raise ValueError(f"global ends[{k}] 标记异常")
            obj.ends.append(struct.unpack_from("<I", obj.g_tail, off + 1)[0])

        s0, e0 = obj.starts[0], obj.ends[0]
        if not (0 <= s0 < e0 <= buf_len):
            raise ValueError(f"global sec[0] 越界: [{s0}..{e0}]")
        obj.raw_sec0_bytes = bytes(obj.g_buf[s0:e0])
        node, end_off = decode_nvl_value(obj.g_buf, s0)
        if end_off != e0:
            raise ValueError(f"global sec[0] 结束偏移不匹配: 0x{end_off:x} != 0x{e0:x}")
        if node.tag != TAG_DICT:
            raise ValueError(f"global sec[0] 根类型非字典: {node.tag}")
        obj.sf_root = node
        return obj

    def to_bytes(self) -> bytes:
        new_sec0 = serialize_nvl_value(self.sf_root)
        s0, old_e0 = self.starts[0], self.ends[0]
        delta = len(new_sec0) - (old_e0 - s0)

        new_starts = list(self.starts)
        new_ends = list(self.ends)
        new_tail = bytearray(self.g_tail)

        if delta == 0:
            new_buf = bytearray(self.g_buf)
            new_buf[s0:old_e0] = new_sec0
        else:
            max_end = max(self.ends)
            if max_end < old_e0 or max_end > len(self.g_buf):
                raise ValueError(f"global g_buf 边界异常: max_end={max_end}, old_e0={old_e0}")
            new_max_end = max_end + delta
            cap = self.g_buf_capacity
            while new_max_end > cap:
                cap += 262144
            new_buf = bytearray(cap)
            if s0 > 0:
                new_buf[0:s0] = self.g_buf[0:s0]
            new_buf[s0 : s0 + len(new_sec0)] = new_sec0
            new_buf[old_e0 + delta : max_end + delta] = self.g_buf[old_e0:max_end]

            new_ends[0] = old_e0 + delta
            for k in range(1, 4):
                if new_starts[k] >= old_e0:
                    new_starts[k] += delta
                if new_ends[k] >= old_e0:
                    new_ends[k] += delta

            for k in range(4):
                struct.pack_into("<I", new_tail, self.starts_offset_in_tail + k * 5 + 1, new_starts[k])
                struct.pack_into("<I", new_tail, self.ends_offset_in_tail + k * 5 + 1, new_ends[k])

        dec = bytearray()
        dec.extend(self.header_before_buf)
        dec.extend(struct.pack("<I", len(new_buf)))
        dec.extend(new_buf)
        dec.extend(new_tail)

        compressed = bz2.compress(bytes(dec), compresslevel=9)
        return bytes([self.version_byte]) + compressed

    def save(self, target_path: Optional[str] = None) -> bytes:
        out_path = os.path.abspath(target_path or self.path)
        if not out_path:
            raise ValueError("未指定 global.nvlsav 保存路径")
        payload = self.to_bytes()
        recheck = GlobalSaveFile.from_bytes(payload)
        if len(recheck.sf) != len(self.sf):
            raise IOError("global.nvlsav 写前重解析键数量不一致")

        tmp_path = out_path + ".tmp"
        with open(tmp_path, "wb") as fp:
            fp.write(payload)
            fp.flush()
            os.fsync(fp.fileno())
        os.replace(tmp_path, out_path)

        disk = GlobalSaveFile.load(out_path)
        self.path = out_path
        self.g_buf = disk.g_buf
        self.g_buf_capacity = disk.g_buf_capacity
        self.g_tail = disk.g_tail
        self.starts = disk.starts
        self.ends = disk.ends
        self.raw_sec0_bytes = disk.raw_sec0_bytes
        return payload

    def get_cglist(self) -> "OrderedDict[str, bool]":
        res: "OrderedDict[str, bool]" = OrderedDict()
        node = self.sf.get("cglist")
        if node is None or node.tag != TAG_DICT:
            return res
        for k, v in node.value.items():
            if k is not None:
                res[k] = bool(v.value) if v.tag == TAG_BOOL else False
        return res

    def set_cg(self, key: str, unlocked: bool) -> None:
        node = self.sf.get("cglist")
        if node is None or node.tag != TAG_DICT:
            node = NvlValue.from_dict(OrderedDict())
            self.sf["cglist"] = node
        node.value[key] = NvlValue.from_bool(bool(unlocked))

    def get_endlist(self) -> "OrderedDict[str, bool]":
        res: "OrderedDict[str, bool]" = OrderedDict()
        node = self.sf.get("endlist")
        if node is None or node.tag != TAG_DICT:
            return res
        for k, v in node.value.items():
            if k is not None:
                res[k] = bool(v.value) if v.tag == TAG_BOOL else False
        return res

    def set_end(self, key: str, unlocked: bool) -> None:
        node = self.sf.get("endlist")
        if node is None or node.tag != TAG_DICT:
            node = NvlValue.from_dict(OrderedDict())
            self.sf["endlist"] = node
        node.value[key] = NvlValue.from_bool(bool(unlocked))

    def get_achievements(self) -> List[bool]:
        node = self.sf.get("achievement")
        if node is None or node.tag != TAG_LIST:
            return [False] * 70
        return [bool(el.value) if el.tag == TAG_BOOL else False for el in node.value]

    def set_achievement(self, index: int, unlocked: bool) -> None:
        node = self.sf.get("achievement")
        if node is None or node.tag != TAG_LIST:
            node = NvlValue.from_list([NvlValue.null() for _ in range(70)])
            self.sf["achievement"] = node
        while len(node.value) <= index:
            node.value.append(NvlValue.null())
        node.value[index] = NvlValue.from_bool(True) if unlocked else NvlValue.null()


def create_demo_slot_save(slot: int = 0) -> SlotSaveFile:
    obj = SlotSaveFile()
    obj.slot_index = int(slot)
    obj.timestamp_binary = datetime_to_dotnet_binary(datetime.datetime(2026, 12, 30, 20, 0, 0))
    obj.buf1_capacity = 262144

    chars = OrderedDict()
    for cname in [
        "兔牙", "喵爷", "奶糖", "小青", "土地", "熊三", "韭菜精", "虎子",
        "素贞", "人类女孩", "黄牛精", "村长", "扁蓝", "客服", "联动",
    ]:
        chars[cname] = NvlValue.from_dict(
            OrderedDict(
                [
                    ("love", NvlValue.from_int(1)),
                    ("subtask", NvlValue.from_int(1)),
                    ("partner", NvlValue.from_bool(False)),
                ]
            )
        )

    myitem = [NvlValue.null() for _ in range(204)]
    for sid, cnt, onsale in [(1, 120, True), (2, 80, True), (3, 60, False)]:
        myitem[sid] = NvlValue.from_dict(
            OrderedDict(
                [
                    ("id", NvlValue.from_int(sid)),
                    ("count", NvlValue.from_int(cnt)),
                    ("onsale", NvlValue.from_bool(onsale)),
                    ("order_today", NvlValue.from_int(0)),
                    ("order_thisweek", NvlValue.from_int(0)),
                    ("order_lastweek", NvlValue.from_int(25)),
                    ("purchased_number", NvlValue.from_int(cnt)),
                    ("purchased_money", NvlValue.from_int(0)),
                    ("index", NvlValue.from_int(8000 + sid)),
                ]
            )
        )

    sale_index = OrderedDict((f"type{i}", NvlValue.from_int(50)) for i in range(1, 19))
    sale_index["advfree"] = NvlValue.from_int(10)
    sale_index["advpay"] = NvlValue.from_int(10)
    sale_index["basic"] = NvlValue.from_int(100)
    dungeon = OrderedDict((f"map{i}", NvlValue.from_int(1 if i == 1 else 0)) for i in range(1, 6))

    f_dict = OrderedDict(
        [
            ("myitem", NvlValue.from_list(myitem)),
            ("Year", NvlValue.from_int(2020)),
            ("Month", NvlValue.from_int(5)),
            ("Date", NvlValue.from_int(13)),
            ("Day", NvlValue.from_int(1)),
            ("Stage", NvlValue.from_int(0)),
            ("Week", NvlValue.from_int(5)),
            ("Status", NvlValue.from_int(4)),
            ("money", NvlValue.from_int(50000)),
            ("money_week_start", NvlValue.from_int(50000)),
            ("story_route", NvlValue.from_int(1)),
            ("fans_number", NvlValue.from_int(300)),
            ("fans_number_week_start", NvlValue.from_int(280)),
            ("fans_variability", NvlValue.from_int(0)),
            ("store_fame", NvlValue.from_int(100)),
            ("store_fame_week_start", NvlValue.from_int(95)),
            ("service_ability", NvlValue.from_int(30)),
            ("research_ability", NvlValue.from_int(20)),
            ("warehouse_size", NvlValue.from_int(1000)),
            ("warehouse_size_week_start", NvlValue.from_int(1000)),
            ("warehouse_temp", NvlValue.from_int(0)),
            ("warehouse_ability", NvlValue.from_int(0)),
            ("warehouse_level", NvlValue.from_int(3)),
            ("service_number", NvlValue.from_int(0)),
            ("processed_service", NvlValue.from_int(10)),
            ("service_today", NvlValue.from_int(0)),
            ("service_special", NvlValue.from_int(0)),
            ("amount_level", NvlValue.from_int(1)),
            ("taste_level", NvlValue.from_int(1)),
            ("research_level", NvlValue.from_int(1)),
            ("amount_progress", NvlValue.from_int(0)),
            ("taste_progress", NvlValue.from_int(0)),
            ("research_progress", NvlValue.from_int(0)),
            ("DungeonOpen", NvlValue.from_int(0)),
            ("MarketOpen", NvlValue.from_int(0)),
            ("GoOutOpen", NvlValue.from_int(1)),
            ("actionpoint", NvlValue.from_int(40)),
            ("actionpoint_max", NvlValue.from_int(40)),
            ("isNewGamePlus", NvlValue.from_bool(False)),
            ("sale_index", NvlValue.from_dict(sale_index)),
            ("dungeon", NvlValue.from_dict(dungeon)),
            ("CharacterData", NvlValue.from_dict(chars)),
            ("taskhint", NvlValue.from_str("示例存档：测试经营与角色修改")),
        ]
    )
    obj.f_root = NvlValue.from_dict(f_dict)
    sec0 = b"\x03\x00\xff\x7f" + b"\x00" * 16
    sec1 = serialize_nvl_value(obj.f_root)
    sec2 = b"\x1f\x00\xff\x7f" + struct.pack("<I", 100) + b"\x00" * 16

    obj.buf1 = bytearray(obj.buf1_capacity)
    s0, e0 = 0, len(sec0)
    s1, e1 = e0, e0 + len(sec1)
    s2, e2 = e1, e1 + len(sec2)
    obj.buf1[s0:e0] = sec0
    obj.buf1[s1:e1] = sec1
    obj.buf1[s2:e2] = sec2

    obj.starts = [s0, s1, s2] + [e2] * 14
    obj.ends = [e0, e1, e2] + [e2] * 14
    obj.buf2 = b"\x00" * 262656
    obj.tail = b"\x80\x02\x00\x00\x00\x00\x00\x00\x00\x05\x00\x00\x00\x80\x02\x00\x00\x00\x05\x00\x00\x00\x05\x00\x00\x00"
    obj.raw_sec1_bytes = sec1
    return SlotSaveFile.from_bytes(obj.to_bytes())


def create_demo_global_save() -> GlobalSaveFile:
    obj = GlobalSaveFile()
    obj.version_byte = 2
    obj.header_before_buf = b"\xff-\x00\x00\x00NVLMaker.CacheableSerializer, Assembly-CSharp\t"
    obj.g_buf_capacity = 262144

    sf_dict = OrderedDict(
        [
            ("autoModeSpeed", NvlValue.from_float(50.0)),
            ("cglist", NvlValue.from_dict(OrderedDict([("CG_mon001", NvlValue.from_bool(True))]))),
            ("endlist", NvlValue.from_dict(OrderedDict())),
            ("achievement", NvlValue.from_list([NvlValue.from_bool(True) if i == 0 else NvlValue.null() for i in range(70)])),
            ("use_joykey", NvlValue.from_bool(True)),
            ("language", NvlValue.from_str("schinese")),
            ("recentSaveNum", NvlValue.from_int(0)),
        ]
    )
    obj.sf_root = NvlValue.from_dict(sf_dict)
    sec0 = serialize_nvl_value(obj.sf_root)
    sec1 = b"\x00" * 16
    sec2 = b"\x00" * 16
    sec3 = b"\x00" * 16

    obj.g_buf = bytearray(obj.g_buf_capacity)
    s0, e0 = 0, len(sec0)
    s1, e1 = e0, e0 + len(sec1)
    s2, e2 = e1, e1 + len(sec2)
    s3, e3 = e2, e2 + len(sec3)
    obj.g_buf[s0:e0] = sec0
    obj.g_buf[s1:e1] = sec1
    obj.g_buf[s2:e2] = sec2
    obj.g_buf[s3:e3] = sec3

    obj.starts = [s0, s1, s2, s3]
    obj.ends = [e0, e1, e2, e3]

    tail = bytearray(b"\xffS\x00\x00\x00System.Collections.Generic.List`1[[System.Int32, mscorlib,%core%]], mscorlib,%core%")
    tail.extend(struct.pack("<I", 4))
    obj.starts_offset_in_tail = len(tail)
    for v in obj.starts:
        tail.append(0x08)
        tail.extend(struct.pack("<I", v))
    tail.extend(b"\xfe\x01\x00")
    tail.extend(struct.pack("<I", 4))
    obj.ends_offset_in_tail = len(tail)
    for v in obj.ends:
        tail.append(0x08)
        tail.extend(struct.pack("<I", v))
    obj.g_tail = tail
    obj.raw_sec0_bytes = sec0
    return GlobalSaveFile.from_bytes(obj.to_bytes())
