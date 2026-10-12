# Changelog

本项目的所有重要变更都记在这里。格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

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
