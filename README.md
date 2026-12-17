# usecasefigure — 中文 UML 用例图生成器

把「参与者 → 用例 → 被包含/扩展用例」的一份 JSON 描述，一键生成**矢量 UML 用例图**（SVG）：参与者是火柴人、画在系统边界之外，用例是椭圆，关联线实线无箭头，include/extend 虚线带箭头 + 《》标签。全黑细线、无灰底、无阴影、无彩色填充。

Turn a JSON description of actors, use cases and include/extend relations into a clean SVG UML use case diagram. Zero mandatory dependencies.

**设计取向：内容交给 LLM，几何交给脚本。** 大模型负责从需求文档里抽出参与者、用例与 include/extend 关系、拼成 JSON；生成器只做确定性渲染——椭圆坐标、连线落点、参与者分布、自检全部由代码计算，出现 `crossing` 还会自动重试修正。这样出图结果稳定可复现，不会因「模型凭感觉排版」而每次都不一样。

<p>
  <img src="examples/case2-community-both-sides/output/png/example2-both-sides.png" alt="example: both-sides layout" width="70%">
</p>

*示例：智慧社区物业管理系统，8 个用例，业主与定时任务在左、物业管理员在右（1046×917）。同一个仓库里还有三列版式的示例，见 [`examples/`](examples)。*

---

## 快速开始

不需要 `pip install`，也没有强制依赖，Python 3.8+ 就能跑。

```bash
# 三列版式：参与者左 / 主用例中 / 被包含·扩展用例右
python scripts/gen_use_case.py \
  examples/case1-library-three-column/spec.json -o out/example1.svg

# 两侧版式：用例单列，参与者在左右两侧（总用例图）
python scripts/gen_use_case.py \
  examples/case2-community-both-sides/spec.json -o out/example2.svg
```

Windows 上有包装脚本，会自己找解释器：

```powershell
.\scripts\draw.ps1 .\examples\case2-community-both-sides\spec.json -o .\out\fig.svg
```

跑完会打印自检行和产物路径，**自检里六项硬指标全 0 才算生成合格**，不合格以退出码 1 结束：

```
size=1046x917 cases=8 actors=3 overlap=0 crossing=0 out=0 actor_gap=0 missing=0 label_cover=0 line_cross=0 -> OK
SVG -> examples/case2-community-both-sides/output/example2-both-sides.svg
```

注意：自检**先写文件再校验**。六项不全 0 时 SVG 已经落盘（内容是最后一次尝试的结果），
只是退出码为 1——别把它当成品交付。`--force` 只是把退出码压成 0，不影响文件是否写出。
输出目录不存在时会自动创建。

末位的 `line_cross` 是**提示项**，不参与合格判定：它统计连线之间的交叉次数。连线交叉不违反
UML 规范（规范只约束语法与语义，不管布局），但会降低可读性，所以照报不误、由你决定要不要处理。

## 它产出的图长什么样

| 特性 | 说明 |
|---|---|
| 矢量 SVG | Word 2016+ / LibreOffice 可直接插入，缩放不模糊（LaTeX 需 `svg` 宏包等额外转换步骤） |
| 无填充色 | 椭圆与边界矩形一律 `fill="none"` + `stroke="black"`；另有白色底衬 `rect` 铺满画布，以及《include》《extend》标签背后各一块白色遮罩（防虚线压字） |
| 只有虚线关系带箭头 | 关联线实线**无**箭头；《include》《extend》虚线**有**箭头 |
| 火柴人在框外 | 参与者一律落在系统边界矩形之外 |
| 连线落到边界 | 关联线从火柴人手部点出发，交于椭圆边界（按方向解椭圆方程），不扎进椭圆内部 |
| 六项自检 | 椭圆相交、连线穿用例、图元越界（含参与者）、参与者间距、文字缺失、标签压线，任一不为 0 即失败 |
| 连线交叉提示 | 额外统计连线之间的相交次数（`line_cross`），只提示不判失败——UML 规范不禁止交叉 |
| 自动外推 | 自检发现连线擦过中间用例时，自动把**出问题那一侧**的参与者外推 260px 重试（最多 3 次） |

## 为什么适合配合 Agent 使用

这个工具把「写什么」和「怎么画」彻底分开：

| 环节 | 谁来做 | 理由 |
|---|---|---|
| 理解需求、抽出参与者 / 用例 / 关系 | LLM | 本来就是模型擅长的：读文档、归纳、命名 |
| 判断 `include` 还是 `extend`、方向别写反 | LLM 照规则填 | `SKILL.md` 里给了判定规则与正例，照着填即可 |
| 拼成 JSON | LLM | 纯文本，格式错了解析器会直接报错，不会静默出错 |
| 椭圆坐标、连线落点、参与者分布 | 脚本 | 确定性计算，不靠模型猜 |
| 判断这张图对不对 | 脚本自检 | 六项硬指标全 0 才产出；`crossing` 会自动外推参与者重试，`line_cross` 另给交叉提示 |

对 agent 来说这是一份很干净的契约：**产出一份 JSON → 跑一条命令 → 读那一行自检输出**。
不需要让模型去看图片，也不需要它估算坐标——那正是它最容易出错的地方。
自检不过时终端会指明问题（例如「管理员 → 经营统计 穿过 设备巡检」），agent 据此调整输入再跑一次即可。

## 两种版式

| 版式 | 触发方式 | 长什么样 | 适用 |
|---|---|---|---|
| **`three-column`**（默认） | 不传 `--layout` | 参与者竖排在左，主用例一列居中，`include`/`extend` 出的用例在右列 | **分模块画用例图**，每个模块一张 |
| **`both-sides`** | `--layout both-sides` | 用例单列居中，参与者在左右两侧（由 `side` 决定） | **总用例图**，一张看全系统 |

版式也可以写进 spec（`"layout": "both-sides"`），命令行 `--layout` 优先级更高。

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
| `actors[].side` | `left` / `right`，默认 `left`。**两种版式都生效**；但 `three-column` 下放右侧会跟右列的附加用例抢横向空间，很容易触发 `crossing`（实测宽度从 1046 涨到 1991 仍不过）——`three-column` 建议全员留在左侧 |
| `use_cases[].name` | 主用例名（画在中列） |
| `use_cases[].actors` | 与该用例有**关联**（实线）的参与者；可多个 |
| `relations[]` | `from` 含/扩展 `to`；`kind` 为 `include` / `extend` |

关键规则（照 UML 来，**别写反**）：

- `include`：`from` 是主用例，`to` 是被包含的**公共步骤**。例：`借阅图书 include 校验借阅限额`
- `extend`：`from` 是**扩展/可选用例**，`to` 是被扩展的**基础用例**。例：`超期罚款缴纳 extend 归还图书`
- 两种情况箭头**都指向 `to`**
- 出现在 `relations` 里、但没写在 `use_cases` 里的用例名会自动建成右列用例
- `use_cases` 里没写 `actors` 的用例就没有关联线（相当于只被 include/extend 挂靠）
- 参与者名只出现在 `use_cases[].actors`、没在 `actors` 里声明也能用（自动补到左侧）

## 参数

| 参数 | 作用 |
|---|---|
| `--layout three-column\|both-sides` | 覆盖 spec 里的版式 |
| `--gap-main 88` | 主用例行距 |
| `--gap-extra 78` | 右列（被包含/扩展）用例行距 |
| `--min-actor-gap 110` | 参与者最小纵向间距，低于此值自动撑开 |
| `--font-size 14` / `--wrap-width 168` | 用例字号 / 自动换行宽度 |
| `--box-pad 80` | 边界框到用例的内边距 |
| `--max-relax 3` | 连线擦过中间用例时自动外推的重试次数（0 = 关闭） |
| `--font "<font-family>"` | 覆盖字体链 |
| `--force` | 自检不通过时把退出码压成 0（**文件无论如何都会写出**，此开关不改变这一点） |
| `-q` | 不打印细节 |
| `-o <文件.svg>` | 输出路径 |

## 自检项

| 字段 | 含义 | 合格值 |
|---|---|---|
| `overlap` | 两个用例椭圆相交 | 0 |
| `crossing` | 连线穿过无关用例（起终点双方以外的第三个椭圆） | 0 |
| `out` | 边界框、用例椭圆**或参与者**越出画布 | 0 |
| `actor_gap` | 同一侧参与者纵向间距 < 110，火柴人叠在一起 | 0 |
| `missing` | 标题 / 用例名 / 参与者名在本体中缺失 | 0 |
| `label_cover` | 《include》/《extend》标签的白底衬压住了某条连线或用例 | 0 |
| `line_cross` | 连线之间相交（**提示项，不判失败**） | 建议 0 |

`crossing`、`missing`、`out`、`label_cover` 都会打印明细（哪条线穿了哪个用例、缺哪些字、哪个图元越界、
哪个标签压住了哪条线），便于直接定位。每一项都对应一个曾经真实发生过的 bug，详见 `SKILL.md` 的「坑」章节。

`label_cover` 查的是「标签把线盖断了」：《include》标签带白底衬（否则文字压在虚线上看不清），
早期版本把标签钉在关系线中点、固定偏移，白底衬会盖住恰好从那里经过的关联线（实测压住 71px），
那条线看起来断了一截。现在标签在**所有连线画完之后**才摆，沿关系线中段向两侧法向逐级偏移，
直到外接盒不压任何连线 / 用例 / 边界框 / 其他标签为止。

`line_cross` 也附带明细（例如 `定时任务→费用核算 × 物业管理员→设备巡检`）。它高发的场景是：
**同一侧有多个参与者，其中一个的目标用例区间被另一个完全包住**——此时无论谁上谁下，跨过去的那条线
必定与对方相交。常规解法是把「目标区间较小、被包住」的那个参与者换到另一侧（改 spec 里的 `side`）。

## 可选：PNG 预览

**主产物是 SVG。** PNG 只用于快速预览，需要额外的 Node 依赖：

```bash
npm install @resvg/resvg-js --no-audit --no-fund
node scripts/render_svg2png.js out/example1.svg     # 输出到 out/png/
```

没有 Node 也能用：`render_svg2png.js` 会打印一句提示并**正常退出（code 0）**，不污染构建流程。

## 已知限制

1. **字体依赖。** 默认字体链是 `Microsoft YaHei → PingFang SC(macOS) → Noto Sans CJK SC / WenQuanYi Micro Hei(Linux) → SimSun → sans-serif`，**完全不联网**，不加载任何远程字体（产物 SVG 里没有外链、`@font-face` 或 `<image>`）。
观感接近但字形不同，要求必须某一种时用 `--font` 覆盖。
2. **字宽是估算的。** 椭圆宽度按「汉字约 1em」估算，**换成特别窄或特别宽的字体时可能偏小导致文字溢出椭圆**，此时把用例名改短或用 `--wrap-width` 调整换行。
3. **`crossing` 靠外推解决，不是重排。** 一个参与者在最外侧却连向一长列用例的远端时，那条斜线会擦过中间椭圆；本工具的解法是把**该侧**参与者往外推（`--max-relax`），不改变用例顺序。若推 3 次仍报 `crossing`，把该参与者的用例拆到另一张图，或手动调 `--layout`。
4. **尽量别用命令行传中文。** Windows PowerShell 5.1 上直接敲没问题，但如果把调用语句写进一个 **.ps1 脚本**，那个脚本必须存成 UTF-8 **with BOM**，否则中文字面量会被读成 GBK。最稳的做法是把系统名、用例名都写进 JSON。

## 作为 Agent Skill 使用

整目录放进你的 skills 目录即可当成 Agent Skill 用（Claude Code / WorkBuddy / Cursor 等）。
**这是它被设计出来的主要用法**：`SKILL.md` 是给 agent 看的调用手册，里面写了「先问清什么 → JSON 怎么填 → 跑哪条命令 → 看哪行输出判断成败」。

- 对话场景（推荐）：「帮我画张三列用例图」 → agent 读 `SKILL.md`，把需求整理成 JSON，跑命令，凭自检结果决定交付还是重试。
- 命令行场景：人自己写 JSON 直接跑，README 就是这份说明书。

## 变更记录

见 [CHANGELOG.md](CHANGELOG.md)。

## 许可证

MIT License — 详见 [LICENSE](LICENSE)。
