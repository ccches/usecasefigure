# UML 用例图生成器（usecasefigure）

把「参与者 → 用例 → 被包含/扩展用例」的一份 JSON 描述，变成符合中文文档排版惯例的矢量 UML 用例图：
**全黑细线、无灰底、无阴影、无彩色填充**，参与者是火柴人且画在系统边界之外。
（画布上铺了一张白色 `rect` 作不透明白底，《》标签背后有一块白色遮罩防虚线压字——除此之外图上没有任何填充。）

```
usecasefigure/
├─ SKILL.md                                 本文件（agent 手册）
├─ README.md                                面向人的说明
├─ CHANGELOG.md                             变更记录
├─ LICENSE                                  MIT
├─ .gitignore / .gitattributes              仓库杂项（行尾、忽略临时产物）
├─ scripts/
│  ├─ gen_use_case.py                       生成器核心（五项自检 + 交叉提示 + 自动外推）
│  ├─ render_svg2png.js                     SVG → PNG（resvg 2×，可选）
│  ├─ draw.ps1                              一键（Windows，UTF-8 with BOM）
│  └─ draw.sh                               一键（Linux/macOS）
└─ examples/
   ├─ case1-library-three-column/           spec.json + output/{svg, png}
   │                                        三列版式 · 8 主用例 + 5 附加（3 include / 2 extend）
   └─ case2-community-both-sides/           spec.json + output/{svg, png}
                                            两侧版式 · 8 个用例（总用例图）
```

> 本目录是 `usecasefigure` 仓库的完整副本。若在别处改了生成器，
> 同步时用整目录覆盖，不要手工挑文件——分叉维护正是漂移的来源。

## 工作流（照做即可）

1. 问清（或从需求文档提取）：**系统名**、有哪些**参与者**、有哪些**用例**、参与者各关联哪些用例、哪些用例之间有 `include`/`extend`。
2. 写一份 spec JSON（格式见下）。**凡是用例名、参与者名，一律写进 JSON，不要在命令行里传中文。**
3. 跑 `draw.ps1`（Windows）或 `draw.sh`（*nix），或直接调 `gen_use_case.py`。
4. 看终端那行自检：**五项硬指标全 0 才算过**（`overlap` / `crossing` / `out` / `actor_gap` / `missing`）。非 0 时退出码为 1，但 **SVG 已经写出**（是最后一次尝试的结果）——别把坏图交付给用户，照提示改输入再跑。报 `crossing` 时先看它打印的是哪一侧、哪条线。
   行末还有一个 `line_cross`：连线之间的交叉数，**只是提示、不影响成败**。>0 时终端会列出是哪两条线相交；能消就消（见「坑」第 7 条），消不掉也可以交付。
5. 产出 SVG 交给用户；需要预览图再渲染 PNG。

## 命令

```powershell
# 三列版式（参与者左、主用例中、被包含/扩展用例右）—— 分模块用例图
.\scripts\draw.ps1 .\examples\case1-library-three-column\spec.json -o .\out\uc1.svg

# 两侧版式（总用例图）
.\scripts\draw.ps1 .\examples\case2-community-both-sides\spec.json -o .\out\uc2.svg
```

```bash
# Linux / macOS
./scripts/draw.sh examples/case1-library-three-column/spec.json -o out/uc1.svg
```

`draw.ps1` 会自动寻找 Python 解释器（`$env:PYTHON` → `python` → `python3` → `py`，也可 `-Python <exe>` 指定），
并设好 `PYTHONIOENCODING` / 控制台 UTF-8。
**自检不通过会直接非 0 退出**（文件照样写出，但那是最后一次尝试的结果，别直接交付）；
成功后自动补渲染 PNG；加 `-NoPng` 跳过 PNG。

版式也可以写在 spec 里（`"layout": "both-sides"`），命令行 `--layout` 优先级更高。

## 选哪种版式

| 版式 | 长什么样 | 什么时候用 |
|---|---|---|
| **`three-column`**（默认） | 参与者竖排在左，主用例一列居中，`include`/`extend` 出的用例在右列 | **分模块画用例图**（如「用例图 · 财务管理模块」），每个模块一张 |
| **`both-sides`** | 用例单列居中，参与者在左右两侧（`side` 决定左右） | **总用例图**（一张图看全系统），也适合参与者只在一侧的情况 |

`both-sides` 同样支持 `include`/`extend`：右列会放在用例列右边、右侧参与者再往右让位。

## 两个参考案例（已验证可复现）

| | 案例一 | 案例二 |
|---|---|---|
| 系统 | 在线图书借阅平台 | 智慧社区物业管理系统 |
| 版式 | `three-column` | `both-sides`（业主 + 定时任务在左、物业管理员在右） |
| 用例数 | 8 主 + 5 附加（共 13） | 8 |
| 关系 | 3 include + 2 extend | 无 |
| 产出尺寸 | 1046×917 | 1046×917 |
| 线线交叉 | 0 | 0（把定时任务放左侧换来的） |
| 看图 | `case1-…/output/png/example1-three-column.png` | `case2-…/output/png/example2-both-sides.png` |

两个案例的 `output/` 里都存了预期产出的 **SVG + PNG**，可直接打开对标判断「这次生成对不对」。
重新生成后与 `output/` 里的同名 SVG 应当逐字节一致。

## 输入格式：一份 JSON

```json
{
  "system": "在线图书借阅平台",
  "layout": "three-column",
  "actors": [
    { "name": "读者" },
    { "name": "图书管理员" }
  ],
  "use_cases": [
    { "name": "借阅图书", "actors": ["读者"] },
    { "name": "图书上架下架" }
  ],
  "relations": [
    { "from": "借阅图书", "to": "校验借阅限额", "kind": "include" },
    { "from": "超期罚款缴纳", "to": "归还图书", "kind": "extend" }
  ]
}
```

| 字段 | 说明 |
|---|---|
| `system` | 系统名，画在边界框左上角（粗体）；留空则不画 |
| `layout` | `three-column` / `both-sides` |
| `actors[].name` | 参与者名 |
| `actors[].side` | `left` / `right`，默认 `left`。**两种版式都生效**；但 `three-column` 下放右侧会跟右列的附加用例抢横向空间，很容易触发 `crossing`——`three-column` 建议全员留在左侧 |
| `use_cases[].name` | 主用例名（画在中列） |
| `use_cases[].actors` | 与该用例有**关联**（实线）的参与者；可多个 |
| `relations[]` | `from` 含/扩展 `to`；`kind` 为 `include` / `extend` |

关键规则（照 UML 来，**别写反**）：

- `include`：`from` 是主用例，`to` 是被包含的**公共步骤**。例：`借阅图书 include 校验借阅限额`
- `extend`：`from` 是**扩展/可选用例**，`to` 是被扩展的**基础用例**。例：`超期罚款缴纳 extend 归还图书`
- 两种情况箭头**都指向 `to`**；出现在 `relations` 里、但没写在 `use_cases` 里的用例名会自动建成**右列用例**
- `use_cases` 里没写 `actors` 的用例就不会有关联线（相当于只被 include/extend 挂靠）
- 参与者名只在 `use_cases[].actors` 里出现、没在 `actors` 里声明也能用（自动补到左侧）

## 参数速查

| 参数 | 作用 |
|---|---|
| `--layout three-column\|both-sides` | 覆盖 spec 里的版式 |
| `--gap-main 88` | 主用例行距 |
| `--gap-extra 78` | 右列（被包含/扩展）用例行距 |
| `--min-actor-gap 110` | 参与者最小纵向间距，低于此值自动撑开 |
| `--font-size 14` / `--wrap-width 168` | 用例字号 / 自动换行宽度 |
| `--box-pad 80` | 边界框到用例的内边距 |
| `--max-relax 3` | 连线擦过中间用例时，自动外推参与者的重试次数（0=关闭） |
| `--font "<font-family>"` | 覆盖字体链（见 README「已知限制」第 1 条） |
| `--force` | 自检不通过时把退出码压成 0（**文件无论如何都会写出**，此开关不改变这一点） |
| `-q` | 不打印细节 |
| `-o <文件.svg>` | 输出路径；父目录不存在时自动创建 |

## 自检项（五项硬指标全 0 才算通过，否则非 0 退出）

| 字段 | 含义 | 判失败 |
|---|---|---|
| `overlap` | 两个用例椭圆相交 | 是 |
| `crossing` | **连线穿过无关用例**（起终点双方以外的第三个椭圆） | 是 |
| `out` | 边界框或用例越出画布 | 是 |
| `actor_gap` | 同一侧的参与者纵向间距 < 110，火柴人叠在一起 | 是 |
| `missing` | 标题 / 用例名 / 参与者名在本体中缺失 | 是 |
| `line_cross` | 连线之间相交 | **否**，只是提示 |

`crossing` 和 `missing` 会打印具体是哪条线穿了哪个用例、缺哪些字，便于直接定位。
`line_cross` > 0 时同样会列出相交的线对。

`line_cross` 为什么不判失败：UML 规范只约束语法与语义（谁能连谁、箭头指向哪、关系类型），
**没有一条**规定连线不得相交——交叉是布局问题，不是建模错误。主流工具（StarUML、EA、
PlantUML、draw.io）自动布局默认都会出交叉。所以这里只报数、由人决定要不要处理。

## 布局公式（对齐样例比例）

```
首行主用例 cy = 152          主用例行距 88        右列用例行距 78
三列 x：参与者 108 ｜ 主用例 480 ｜ 附加用例 845
两侧 x：参与者 左 170 / 右 = 框右 +150        参与者最小间距 110
边界框内边距 80（上方给标题留 50）            画布外缘再留 46
用例椭圆：宽 = max(150, 文字宽+46)，高 = max(46, 26 + 21×行数)
```

右列用例的纵向位置由**依赖深度**和**被挂靠用例的位置**共同决定：
先按深度分层，同层按挂靠点居中，再保证相邻不小于 78，避免箭头挤成一团。

## 七个必踩的坑（已内置防呆）

1. **单点扇形会擦过中间用例** —— 一个参与者在最右/最左，却连向一长列用例的远端时，
   那条斜线会从中间的椭圆里穿过去（实测：管理员连「经营统计」，斜穿「设备巡检」）。
   仅把参与者再往外推就够——线越平缓越不会擦到。`--max-relax` 会自动做这件事：
   自检报出是哪一侧出的问题，就只推那一侧，最多 3 次（每次 260px）。
   **只推有问题的那一侧**很重要：两侧都推会白留几百像素空白。
2. **边界框不能用「收缩自己」去躲参与者** —— 曾经写成「参与者与框重叠就把框收窄」，
   结果框被收成 60px 宽、把椭圆切掉了。正确做法是**框只按用例算，参与者一律推到框外**。
3. **D 字形连线不是用例图** —— 关联线必须从**火柴人的手部点**（`cx±16, cy-16`）出发、
   落在**椭圆边界**上（按方向解椭圆方程取交点），不能连到椭圆中心；
   否则线头会扎进椭圆内部。`edge_point()` 负责这件事。
4. **参与者会叠在一起** —— 用例少（比如 3 个）而参与者多（3 个）时，
   按比例均分出的间距可能只有 50px，两个火柴人直接重叠。
   实测火柴人整体高约 104px ⇒ 最小间距取 110；`actor_gap` 专查这个。
5. **`.ps1` 必须存成 UTF-8 with BOM** —— PowerShell 5.1 会把无 BOM 的 UTF-8 按 GBK 读，
   中文字符串被错解、甚至撑破引号导致语法错误。另外 resvg 缺失时 node 会往 stderr
   写东西，`$ErrorActionPreference='Stop'` 下会被当成致命错误，因此渲染那一段临时改成 `'Continue'`。
6. **`three-column` 里别把参与者放右侧** —— `side` 在两种版式下都生效，但三列版式的右列已经被
   `include`/`extend` 用例占满了。实测把「读者」改成 `side: right`：参与者被推到右列外侧、
   画布从 1046 涨到 1991，外推 3 次后 `crossing` 仍是 2（连线横穿右列椭圆）。
   三列版式就老老实实全员 `left`，要分左右请用 `both-sides`。
7. **同一侧的两个参与者，连线会交叉** —— 判据是**目标区间是否被包住**：若 A 连第 2~8 个用例、
   B 只连第 6 个，则 B 的目标区间完全落在 A 里面，无论谁上谁下，总有一条线要横穿过去。
   实测案例二：两个参与者都在右侧时 `line_cross=2`；把「定时任务」换到左侧就变成 0，
   画布还从 1306×917 缩到 1046×917。调换两者上下顺序反而涨到 5 处——**换侧才是解，排序不是**。
   `line_cross` 只提示不拦截（UML 规范不禁止交叉），但要交付得干净就改 `side`。
   同侧参与者如果想少交叉，目标区间应尽量**分离且顺序单调**：上面的人连上面的用例。

## 已知取舍

- **字体是回退链，不是打包字体**：`Microsoft YaHei → PingFang SC → Noto Sans CJK SC →
  WenQuanYi Micro Hei → SimSun → sans-serif`，不联网、不加载远程字体，不同系统字形会略有差异。
- **`crossing` 靠外推解决，不是重排用例**：推 3 次仍报 `crossing` 就该拆图，而不是继续加推力
  （图会被推得很宽）。
- **文字宽度是估算的**：换非默认字体后可能偏小，必要时用 `--wrap-width` 或缩短用例名。

## 变更记录

- v1：三列版式（参与者左 / 主用例中 / 被包含扩展用例右）+ 关联实线 + include/extend 虚线箭头 + 《》标签；
  自检 `overlap` / `out` / `missing`
- v2：加 `--layout both-sides`（总用例图，参与者分列两侧，也支持 include/extend）；
  参与者最小间距 110 防重叠；加 `actor_gap` 自检；修「边界框收缩误伤椭圆」
- v3：加 `crossing` 自检（连线穿过无关用例）与 `--max-relax` 按侧自动外推重试；
  加 `--box-pad`；两个可复现案例 + `draw.ps1` 一键脚本；`draw.sh` 跨平台包装
- v4：开源化——包装脚本改为运行时探测解释器（不再硬编码绝对路径）、补跨平台字体回退链、
  示例产出改用英文文件名、补 `out` 自检项说明
- v7：新增 `line_cross`（连线之间交叉）检测——只报数、不判失败，因为 UML 规范不禁止交叉；
  案例二把「定时任务」从右侧换到左侧，交叉 2 → 0，画布 1306×917 → 1046×917；
  补「坑」第 7 条（同侧多参与者的目标区间被包住必然交叉，换侧才是解）
- v6：收尾整理——删掉参数表里重复的一行 `--font`；`--force` 的 `--help` 文本改为与实际一致
  （原本写「照样出图」，实际它只压退出码）；「无底色」改为「无灰底 / 无彩色填充」，
  与「画布有白色底衬、`《》` 标签有白色遮罩」不再冲突；resvg 缺失提示补 `NODE_PATH` 线索；
  本地 skill 副本与本仓库统一为同一份文件（此前生成器的字体链与 docstring 已经漂移）

## 安全

只用 Python/Node 标准库 + resvg，**无网络请求、无注册表写入**，仅读写命令行显式给出的路径。
`gen_use_case.py` 不 import subprocess / os.system；`draw.ps1` / `draw.sh` 只调用同目录两个脚本。
