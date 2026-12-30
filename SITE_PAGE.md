+++
title = 'bunny-eshop-trainer：小白兔电商全能修改器'
date = '2026-12-30T20:42:00+08:00'
draft = false
summary = '面向 Steam 版《小白兔电商》（Bunny eShop，AppID 1111460，buildid 20258508）的 PyQt5 深空暖橙现代风全能修改器，实现 NVLMaker 槽位存档（*.nvlsav）与全局存档（global.nvlsav）位精确无损读写、区段变长平移同步、SHA256 隔离备份与运行中硬性锁写保护。'
tags = ['Python', 'PyQt5', '逆向工程', '开源项目', '游戏修改器']
categories = ['项目']
math = false
[cover]
  image = 'images/bunny-eshop-trainer-cover.jpg'
  alt = '小白兔电商全能修改器深空暖橙封面'
+++

**bunny-eshop-trainer** 是一个面向 Steam 版《小白兔电商》（`Bunny eShop`，AppID `1111460`，实测版本 `buildid 20258508`）的 **PyQt5 深空暖橙现代风单窗口存档编辑器与防冲突辅助工具**。

由于 FLiNG Trainer 未收录《小白兔电商》，而社区多为早期 8 项老修改器或零散 CE 表，本项目基于对本机 NVLMaker 存档格式的实测解析，打造了更稳定、可跨小版本复用的离线位精确编辑方案。

{{< download file="https://github.com/yizang215/bunny-eshop-trainer/releases/download/v1.0.0/Bunny-eShop-Trainer-v1.0.0.exe" title="小白兔电商全能修改器 v1.0.0（Windows 单文件）" desc="GitHub Releases 官方构建 · 对齐 AppID 1111460 / buildid 20258508 · 免安装单文件" type="EXE" >}}

## 核心功能模块

| 模块 | 主要能力 | 安全与校验 |
|---|---|---|
| `1. 店铺经营与属性` | 资金自由修改（+10万/100万/1000万/9999万，同步本周起始值）、粉丝/声誉、行动力、三项能力、仓库容量、各级研发、客服工单清零、日期路线与 3 档经营预设 | 附槽位缩略图 `nvlmaker_save{N}.jpg` 预览与当前任务提示 |
| `2. 角色好感与支线` | 全 15 位角色（兔牙、喵爷、奶糖、小青、土地、熊三等）`love`、`subtask`、`partner` 表格编辑，支持一键全员好感 100 / +10 / 全员伙伴 | 保持 `CharacterData` 原始键顺序与变体类型标签 |
| `3. 商品库存与市场` | 203 个商品槽位检索与已拥有筛选、一键补货 +999、解锁全部槽位、上架/下架；21 项 `sale_index` 品类市场热度一键拉满；5 张探索地图解锁 | 新增条目触发区段变长平移，自动同步 `starts`/`ends` 并校验后续区段逐字节无损 |
| `4. 全局图鉴与成就` | 独立读写 `global.nvlsav`：已登记 `cglist` 检索与一键解锁、70 项游戏内 `achievement` 勾选与全解锁、自动播放速度/语言/手柄设置 | 同步更新尾部 Wire 编码 `List<Int32>` 偏移表，不臆造未知键名 |
| `5. 监控与备份` | 定时监控 `Bunny eShop.exe` 进程状态；一键整目录 SHA256 备份、历史记录校验与一键还原；Steam 云防回滚指引 | 游戏运行中硬性禁写；写前强制隔离备份至 `%LOCALAPPDATA%\BunnyEshopTrainer\backups\` |

## 二进制解析与实测自检结论

- **槽位存档 `*.nvlsav`**：24 字节文件头（魔数 `0a00ff7f` + `slot` + `.NET DateTime.ToBinary()` + BZip2 标志 + 解压长度）+ BZip2 流，核心变量表 `f` 位于 `buf1[starts[1]:ends[1]]`；修改变长时整体平移 `[old_end1:max_end]` 并同步更新全部 17 组区段偏移。
- **全局存档 `global.nvlsav`**：`0x02` + BZip2 流，含 `NVLMaker.CacheableSerializer` 声明、256 KB 缓冲区及尾部 Wire 编码 `List<Int32>` 偏移表；全局变量表 `sf` 位于 `sec[0]`，变长修改后精确重算 `starts[4]`/`ends[4]`。
- **确定性往返验证**：`tests/selftest.py` 在 `D:\Temp` 隔离副本上实测 **8/8 PASS**（全部 7 份真实槽位存档 + `global.nvlsav` 位精确无损往返、定长修改、变长平移与后续区段逐字节保真、SHA256 备份/篡改检测/还原、损坏数据防御与合成存档烟测）。
- **打包产物验证**：`Bunny-eShop-Trainer-v1.0.0.exe` `--self-check` 与 `--probe` 均退出码 `0`；全过程真实存档目录 16 个文件 SHA256 校验完全一致。

## 开源仓库与校验

- 仓库主页：[yizang215/bunny-eshop-trainer](https://github.com/yizang215/bunny-eshop-trainer)
- 版本下载：[Releases v1.0.0](https://github.com/yizang215/bunny-eshop-trainer/releases/tag/v1.0.0)
- `Bunny-eShop-Trainer-v1.0.0.exe`（`38,378,025` 字节 / `36.60 MB`）
- SHA256：`07BC5F090E0AB4113E78E63D344415524B195F516EDB8C01C8A2FE14C604603C`
