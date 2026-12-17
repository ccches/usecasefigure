# Changelog

本项目的所有重要变更都记在这里。格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [0.2.0] - 2026-12-17

修掉两个「自检说 OK、图却是坏的」的问题，并新增一项硬自检。

### Fixed
- **P0 参与者溢出画布，自检却报 `out=0 -> OK`、退出码 0，静默交付坏图。**
  `out` 原先只检查系统边界框与用例椭圆，**不检查参与者**；而 `spread()` 在「用例少、参与者多」时
  用 `mid - (k-1)*min_gap/2` 居中撑开，会算出负 y（实测 1 个用例 + 5 个参与者：第一个火柴人
  头顶 y = -116，整个在画布外，只露出一条腿），`by1` 有 `max(..., y+62)` 兜底而 **`by0` 没有**。
  这正是 README 里反复警告的「自检全 0 但图是坏的」——而自检自己漏了。
  现在两处都修：① 布局阶段把整张图（用例 + 参与者 + 边界框）整体下移，保证顶边至少留 46px；
  ② `out` 计入所有参与者的外接盒，并打印是哪个参与者、头顶与底边坐标、画布高。
  实测该用例从 `861×480`（坏图）变为 `861×642`（全在画布内），`out=0`；
  负向测试（人为把参与者放到负 y）能正确报出 `out=2`。
- **《include》/《extend》标签的白底衬把连线盖断。** 标签原先钉在关系线中点加固定偏移，
  白底衬会压住恰好从那里经过的关联线（实测压住「家庭成员 → 场景联动配置」那条 **71px**），
  那条线看起来断了一截。现在标签在**所有连线、用例、参与者都画完之后**才摆：
  沿关系线中段（t=0.5 优先）向两侧法向逐级偏移，直到外接盒不压任何连线 / 用例 / 边界框 / 其他标签为止；
  陡线优先放右侧、平线优先放上方，与既有图观感一致。
- `missing` 未反转义：名称里含 `& < >` 时被误报缺失、退出码 1，而图本身完全正确。现在先 `html.unescape` 再匹配。
- 删除死代码 `has_extras` 与无效语句 `text = ''.join(re.findall(..., joined)) or joined`（`joined` 已不含标签，findall 必为空）。
- `draw.ps1` 补 `NODE_PATH` 探测：原先从不设置，导致装在受管 node 工作区
  （`%USERPROFILE%\.workbuddy\binaries\node\workspace\node_modules`）的 `@resvg/resvg-js` 找不到，
  每次都打印「Optional dependency is not installed」并静默跳过 PNG。现在沿用已设的 `NODE_PATH`，未设则探测该目录。

### Added
- 新增第六项硬自检 `label_cover`：《include》/《extend》标签压住任何连线或用例即失败，并报出是哪个标签压住了哪条线。
  负向测试已验证（人为把标签盒放到线上 → `label_cover=1`；放到用例上 → `label_cover=2`）。
- 自检行新增 `label_cover` 字段；`out` 越界时打印明细。
- `SKILL.md` 补 YAML frontmatter（`name` / `description` / `agent_created`），此前只有正文、
  作为 Agent Skill 挂载时无法被正确识别与触发。保持 UTF-8 无 BOM + LF。

### Verified
- 两个官方案例重新生成：尺寸不变（均 `1046×917`），六项硬指标全 0（新增 `label_cover=0`），`line_cross=0`。
- 反向测试：把参与者放到画布外 → `out` 正确报数；把标签盒放到连线 / 用例上 → `label_cover` 正确报数。
- README / SKILL.md 同步：自检项五项 → 六项，`out` 补上「或参与者」，新增 `label_cover` 说明。

## [0.1.0] - 2026-10-12

首个版本。

### Added
- `scripts/gen_use_case.py`：JSON 描述 → 矢量 SVG UML 用例图，纯标准库，无第三方依赖。
- 两种版式：`three-column`（参与者左 / 主用例中 / 被包含·扩展用例右，默认）与
  `both-sides`（用例单列、参与者在左右两侧，用于总用例图）。
- 关联线**从火柴人手部点出发、交于椭圆边界**（按方向解椭圆方程），实线无箭头；
  `include` / `extend` 为虚线 + 箭头 + 《》标签，箭头一律指向被指向方。
- 五项自检：`overlap` / `crossing` / `out` / `actor_gap` / `missing`，任一不为 0 即打印
  `-> FAIL` 并以退出码 1 结束。**SVG 在自检之前就已写出**（内容是最后一次重试的结果），
  退出码只表示「这张图能不能交付」；`--force` 只把退出码压成 0，不改变文件是否写出。
- 连线交叉提示 `line_cross`：统计连线之间的相交次数并列出具体线对，**只报数、不判失败**。
  UML 规范只约束语法与语义、不规定布局，交叉本身不是建模错误；它高发于「同一侧两个参与者，
  其中一个的目标用例区间被另一个包住」的场景，解法是把其中一方换到另一侧（改 `side`）。
- `--max-relax`：`crossing` 报错时自动把**出问题那一侧**的参与者外推重试（默认 3 次 × 260px）。
- Windows 包装脚本 `scripts/draw.ps1`（运行时探测 Python，UTF-8 with BOM）与
  `scripts/draw.sh`（Linux / macOS）。
- 可选 PNG 预览 `scripts/render_svg2png.js`（需 Node + `@resvg/resvg-js`，缺失时打印提示并正常退出）。
- 两个可直接复现的案例：`case1-library-three-column`（13 个用例）、`case2-community-both-sides`（8 个用例，
  业主 + 定时任务在左、物业管理员在右，零连线交叉），各自附预期 SVG + PNG。
- `SKILL.md`：作为 Agent Skill 使用时的调用说明。

> 说明：生成器只使用系统字体链，**不联网、不加载远程字体**——产物 SVG 内没有外链、
> `@font-face` 或 `<image>`（虚线箭头用的是内部 `url(#ar)` marker 引用，不是外部资源）。
