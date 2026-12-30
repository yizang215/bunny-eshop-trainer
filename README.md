# 小白兔电商全能修改器（bunny-eshop-trainer v1.0.0）

面向 Steam 版《小白兔电商》（**Bunny eShop**，AppID `1111460`，实测对齐版本 `buildid 20258508`）的 **PyQt5 深空暖橙现代风单窗口中文存档编辑器与运行时防冲突工具**。

## 为什么做这个工具

- **FLiNG Trainer 无同名修改器**：已检索 `https://flingtrainer.com/`，FLiNG 未收录《小白兔电商》；社区仅有早期民间 8 项修改器及零散 CE 表。
- **NVLMaker 存档位精确无损引擎**：实测解析《小白兔电商》全部 `*.nvlsav` 槽位存档与 `global.nvlsav` 全局存档，完整保留变体类型标签（`null/int/bool/float/str/list/dict`）、键顺序及未改 `float` 原始 4 字节，支持区段变长平移与 `starts`/`ends`（及 `global.nvlsav` 尾部 Wire `List<Int32>` 偏移）同步更新。

## 核心功能

1. **店铺经营与核心属性**：
   - 资金 `money` 自由修改（一键 +10万 / +100万 / +1000万 / 设为 9999万，可选同步本周起始值）
   - 粉丝数 `fans_number`、粉丝变动 `fans_variability`、店铺声誉 `store_fame`
   - 行动力 `actionpoint` / 上限 `actionpoint_max`（一键补满 / 设为 999）
   - 客服/研发/仓库三项能力、仓库容量/等级、产量/口味/研发等级与进度、待处理客服工单（一键清零）
   - 游戏日期/周/日、`Stage`/`Status`/`story_route`、二周目及探索/市场/外出开关
   - 内置「起步助力 / 富甲兔商 / 无忧看剧情」三档预设
2. **角色好感与支线（`CharacterData`）**：
   - 全 15 名角色（兔牙、喵爷、奶糖、小青、土地、熊三、韭菜精、虎子、素贞、人类女孩、黄牛精、村长、扁蓝、客服、联动）`love`、`subtask`、`partner` 表格编辑
   - 一键全员好感设为 100 / +10 / 全员设为伙伴 / 支线阶段 +1
3. **商品库存、市场热度与探索（`myitem` / `sale_index` / `dungeon`）**：
   - 203 个商品槽位检索与「仅显示已拥有」筛选（未查明的名称按 `商品 #ID` 如实标注，不臆造）
   - 支持一键补货 +999、解锁全部 203 槽位、已拥有全部上架 / 下架
   - 18 个品类 + 免费/付费推广 + 基础销售指数共 21 项市场热度编辑与一键拉满
   - 5 张探索地图开关
4. **全局图鉴与成就（`global.nvlsav`）**：
   - 独立加载与写回，同样走进程锁写 + SHA256 备份 + 写后重解析校验
   - 已登记 `cglist` 检索与一键解锁、70 项游戏内 `achievement` 勾选与一键全解锁、`autoModeSpeed` / `language` / `use_joykey` 设置
5. **运行时监控与 SHA256 隔离备份**：
   - 定时监控 `Bunny eShop.exe` 进程状态，**游戏运行中硬性锁写防止存档冲突**
   - 每次写回前自动在 `%LOCALAPPDATA%\BunnyEshopTrainer\backups\<timestamp>\` 生成含 `manifest.json` 的隔离备份，支持一键校验与还原
   - 写回采用临时文件原子替换 + 写前/写后双重重解析自检，异常绝不覆盖原存档

## 快速使用

1. **完全退出游戏**（Steam 云防回滚：先退出游戏 → 修改写回 → 再启动游戏读档）。
2. 双击 `dist\Bunny-eShop-Trainer-v1.0.0.exe`（免安装单文件）或运行 `启动修改器.bat`。
3. 确认右上角徽章为绿色 **「✓ 未运行 · 可安全写入」**，选择槽位存档并调整数值，点击 **「安全备份并写回当前槽位」**。

### 命令行参数

```powershell
# 非 GUI 确定性烟测（输出 JSON 报告）
.\Bunny-eShop-Trainer-v1.0.0.exe --self-check

# 只读探测本机游戏安装、buildid、存档目录与进程状态
.\Bunny-eShop-Trainer-v1.0.0.exe --probe

# 对存档目录执行整目录 SHA256 备份
.\Bunny-eShop-Trainer-v1.0.0.exe --backup-saves
```

## 源码运行、测试与打包

```powershell
python trainer.py
python tests\selftest.py
python tools\make_icon.py
pyinstaller --noconfirm --workpath D:\Temp\pyi_bunny --distpath D:\mwj\bunny-eshop-trainer\dist bunny_eshop_trainer.spec
```

## 校验信息

- 适配游戏版本：《小白兔电商》Bunny eShop（Steam AppID `1111460`，`buildid 20258508`）
- 产物：`Bunny-eShop-Trainer-v1.0.0.exe`（`38,378,025` 字节 / `36.60 MB`）
- SHA256：`07BC5F090E0AB4113E78E63D344415524B195F516EDB8C01C8A2FE14C604603C`
- 自检结果：`tests/selftest.py` **8/8 PASS**；打包 EXE `--self-check`、`--probe` 退出码 `0`

## 说明与风险提示

- 修改 `global.nvlsav` 中的游戏内成就不保证自动触发 Steam 云端成就弹窗。
- 存档词典中未直接从加密资源包解析出的商品 ID 如实标为 `商品 #ID`，不编造名称；`cglist` 仅操作存档内已登记条目。
- 尽管已内置 SHA256 隔离备份，修改前仍建议保留一份手动备份。

## 许可证

MIT License © 2026 yizang215
