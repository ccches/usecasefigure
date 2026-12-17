#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_use_case.py —— UML 用例图生成器（纯 Python 标准库，零依赖）

把一份 JSON 描述变成符合中文文档排版惯例的矢量 SVG：
  · 参与者（火柴人）在系统边界之外，无灰色背景、无彩色填充
  · 用例一律椭圆；关联线实线无箭头；include / extend 虚线带箭头 + 《》标签
  · 自动排版（主用例列 → 被包含/扩展用例列 → 参与者列），并自带六项自检 + 连线交叉提示

用法：
  python gen_use_case.py spec.json -o out.svg
  python gen_use_case.py spec.json -o out.svg --layout both-sides

六项自检不通过会以退出码 1 结束（SVG 已写出，是最后一次尝试的结果，别当成品交付）：
  overlap / crossing / out / actor_gap / missing / label_cover
连线交叉（line_cross）只报数、不判失败：UML 规范不禁止交叉，它只是可读性问题。
"""
import argparse
import html
import json
import math
import os
import re
import sys

FONT = "'Microsoft YaHei','PingFang SC','Noto Sans CJK SC','WenQuanYi Micro Hei','SimSun','sans-serif'"

DEFS = (
    '<defs>'
    '<marker id="ar" markerWidth="9" markerHeight="9" refX="9" refY="4.5" orient="auto">'
    '<path d="M0,0 L9,4.5 L0,9 z" fill="black" stroke="none"/>'
    '</marker>'
    '</defs>'
)

# 排版常量（对齐已验证可参考的那批图）
YS = 152.0            # 首行主用例的中心 y


# ---------------------------------------------------------------- 基础图元
def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def text_w(s, fs=14):
    """估算文本宽度：CJK 按 1.0em，ASCII 按 0.53em"""
    w = 0.0
    for ch in s:
        w += fs * 1.0 if ord(ch) > 127 else fs * 0.53
    return w


def wrap(s, fs=14, maxw=168):
    if text_w(s, fs) <= maxw:
        return [s]
    lines, cur = [], ''
    for ch in s:
        if cur and text_w(cur + ch, fs) > maxw:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


class Svg:
    def __init__(self, w, h, font=None):
        self.w, self.h = w, h
        self.font = font or FONT
        self.body = []

    def add(self, s):
        self.body.append('  ' + s)

    def save(self, path):
        head = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
                'viewBox="0 0 %d %d" font-family=%s>'
                % (self.w, self.h, self.w, self.h, '"' + self.font.replace("'", "") + '"'))
        svg = (head + '\n' + DEFS + '\n'
               + '<rect x="0" y="0" width="%d" height="%d" fill="white"/>\n' % (self.w, self.h)
               + '\n'.join(self.body) + '\n</svg>\n')
        with open(path, 'w', encoding='utf-8') as f:
            f.write(svg)
        return path


def T(x, y, s, fs=14, anchor='middle', bold=False):
    w = '600' if bold else 'normal'
    return ('<text x="%.1f" y="%.1f" font-size="%d" text-anchor="%s" '
            'font-weight="%s" fill="black">%s</text>' % (x, y, fs, anchor, w, esc(s)))


def rect(x, y, w, h, sw=1.5, dash=None):
    d = ' stroke-dasharray="%s"' % dash if dash else ''
    return ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" '
            'stroke="black" stroke-width="%s"%s/>' % (x, y, w, h, sw, d))


def line(x1, y1, x2, y2, sw=1.4, dash=None, marker=False):
    d = ' stroke-dasharray="%s"' % dash if dash else ''
    m = ' marker-end="url(#ar)"' if marker else ''
    return ('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="black" '
            'stroke-width="%s"%s%s/>' % (x1, y1, x2, y2, sw, d, m))


class Node:
    """用例椭圆"""

    def __init__(self, name, fs=14, maxw=168):
        self.name = name
        self.fs = fs
        self.lines = wrap(name, fs, maxw)
        self.w = max(150.0, max(text_w(l, fs) for l in self.lines) + 46)
        self.h = max(46.0, 26 + 21 * len(self.lines))
        self.cx = self.cy = 0.0

    @property
    def rx(self):
        return self.w / 2.0

    @property
    def ry(self):
        return self.h / 2.0

    def draw(self, svg):
        svg.add('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="none" '
                'stroke="black" stroke-width="1.5"/>' % (self.cx, self.cy, self.rx, self.ry))
        n = len(self.lines)
        for i, l in enumerate(self.lines):
            y = self.cy + (i - (n - 1) / 2.0) * 21 + 5
            svg.add(T(self.cx, y, l, self.fs))


def edge_point(n, tx, ty):
    """椭圆边界上朝向 (tx,ty) 的交点"""
    dx, dy = tx - n.cx, ty - n.cy
    if dx == 0 and dy == 0:
        return n.cx, n.cy
    t = 1.0 / math.sqrt((dx / n.rx) ** 2 + (dy / n.ry) ** 2)
    return n.cx + dx * t, n.cy + dy * t


def actor_bounds(cx, cy, name, fs=14):
    """火柴人的外接盒：头 cy-48 → 署名 cy+56；横向取文字宽与肩宽的较大者"""
    hw = max(15.0, text_w(name, fs) / 2.0)
    return cx - hw, cx + hw, cy - 48.0, cy + 56.0


def draw_actor(svg, cx, cy, name, fs=14):
    svg.add('<circle cx="%.1f" cy="%.1f" r="10" fill="none" stroke="black" stroke-width="1.5"/>'
            % (cx, cy - 38))
    svg.add(line(cx, cy - 28, cx, cy + 4))
    svg.add(line(cx - 15, cy - 16, cx + 15, cy - 16))
    svg.add(line(cx, cy + 4, cx - 12, cy + 30))
    svg.add(line(cx, cy + 4, cx + 12, cy + 30))
    svg.add(T(cx, cy + 50, name, fs))


def actor_hand(cx, cy, side='left'):
    """参与者伸手的那个点"""
    return (cx + 16, cy - 16) if side == 'left' else (cx - 16, cy - 16)


LABEL_FS = 11        # 《include》/《extend》标签字号


def label_size(s, fs=LABEL_FS):
    """标签外接盒尺寸（白底衬比文字略大一圈）"""
    return text_w(s, fs) + 8.0, fs + 4.0


def label(svg, cx, cy, s, fs=LABEL_FS):
    """《include》/《extend》标签：(cx, cy) 是外接盒中心，白底衬只覆盖文字本身"""
    w, h = label_size(s, fs)
    svg.add('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="white" stroke="none"/>'
            % (cx - w / 2.0, cy - h / 2.0, w, h))
    svg.add(T(cx, cy + fs * 0.36, s, fs))


def _box_hits_seg(box, seg, step=2.0):
    """轴对齐矩形是否压住一条线段（沿线段采样，步长 2px）"""
    rx, ry, rw, rh = box
    x1, y1, x2, y2 = seg
    L = math.hypot(x2 - x1, y2 - y1)
    n = max(2, int(L / step) + 1)
    for i in range(n + 1):
        t = i / n
        x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
        if rx <= x <= rx + rw and ry <= y <= ry + rh:
            return True
    return False


def _box_hits_box(a, b, pad=2.0):
    """两个轴对齐矩形是否相交（含 pad 外扩）"""
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return not (ax + aw + pad < bx or bx + bw + pad < ax
                or ay + ah + pad < by or by + bh + pad < ay)


def place_label(p1, p2, s, avoid_segs, avoid_boxes, placed, W, H, fs=LABEL_FS):
    """给关系标签找一个**不压任何连线 / 用例 / 边界框 / 其他标签**的位置

    沿关系线的中段（t=0.5 优先）向两侧法向偏移，偏移量从「刚好离开自己那条线」起步，
    逐级加大；先命中先返回。返回 (外接盒, 命中数)。命中数 > 0 说明没找到干净位置，
    交给自检的 label_cover 报出来。
    """
    w, h = label_size(s, fs)
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L, dx / L
    # 陡线（竖向为主）标签放右侧，平线放上方 —— 与既有图的观感一致
    pref = (1 if nx > 0 else -1) if abs(dy) >= abs(dx) else (1 if ny < 0 else -1)
    sides = (pref, -pref)
    half = abs(nx) * w / 2.0 + abs(ny) * h / 2.0
    offs = (half + 6.0, half + 14.0, half + 24.0, half + 36.0)

    def hits(box):
        return ([sg for sg in avoid_segs if _box_hits_seg(box, sg)]
                + [b for b in avoid_boxes if _box_hits_box(box, b)]
                + [b for b in placed if _box_hits_box(box, b)])

    first = None
    for off in offs:
        for t in (0.5, 0.42, 0.58, 0.34, 0.66, 0.26, 0.74):
            for side in sides:
                cx = p1[0] + dx * t + nx * off * side
                cy = p1[1] + dy * t + ny * off * side
                box = (cx - w / 2.0, cy - h / 2.0, w, h)
                if box[0] < 4 or box[1] < 4 or box[0] + w > W - 4 or box[1] + h > H - 4:
                    continue
                bad = hits(box)
                if not bad:
                    return box, 0
                if first is None:
                    first = (box, len(bad))
    return first if first else ((p1[0] + dx * 0.5 - w / 2.0, p1[1] + dy * 0.5 - h / 2.0, w, h), 1)


# ---------------------------------------------------------------- 自检
def _inside(n, x, y, k=0.94):
    return ((x - n.cx) / (n.rx * k)) ** 2 + ((y - n.cy) / (n.ry * k)) ** 2 <= 1.0


def _seg_cross(a, b):
    """两条线段是否真正相交：共享端点不算，仅在端点处相触也不算。"""
    x1, y1, x2, y2 = a[0], a[1], a[2], a[3]
    x3, y3, x4, y4 = b[0], b[1], b[2], b[3]
    for p in ((x1, y1), (x2, y2)):
        for q in ((x3, y3), (x4, y4)):
            if abs(p[0] - q[0]) < 0.5 and abs(p[1] - q[1]) < 0.5:
                return False
    d = (x2 - x1) * (y4 - y3) - (y2 - y1) * (x4 - x3)
    if abs(d) < 1e-9:
        return False
    t = ((x3 - x1) * (y4 - y3) - (y3 - y1) * (x4 - x3)) / d
    u = ((x3 - x1) * (y2 - y1) - (y3 - y1) * (x2 - x1)) / d
    return 1e-6 < t < 1 - 1e-6 and 1e-6 < u < 1 - 1e-6


def _check(nodes, actors, segments, joined, expect_texts, canvas=None, fs=14,
           label_boxes=None, box_avoid=None):
    """自检，返回 dict。硬指标：overlap / crossing / out / actor_gap / missing / label_cover；
    line_cross 只作提示。

    actors = [(x, y, 名字), ...] —— 名字用于算火柴人外接盒（文字宽度）。
    label_boxes = [((x, y, w, h), 文字), ...] —— 关系标签的白底衬外接盒。
    """
    names = list(nodes.keys())

    out = 0
    out_detail = []
    if canvas:
        W, H, x0, y0, x1, y1 = canvas
        if x0 < 0 or y0 < 0 or x1 > W or y1 > H:
            out += 1
            out_detail.append('系统边界框越出画布')
        for nm, n in nodes.items():
            if n.cx - n.rx < 0 or n.cy - n.ry < 0 or n.cx + n.rx > W or n.cy + n.ry > H:
                out += 1
                out_detail.append('用例「%s」越出画布' % nm)
        # 参与者同样不能出画布 —— 早期版本只查边界框与椭圆，
        # 于是「用例少、参与者多」时火柴人被排到负 y、整个在画布外，自检却报 out=0。
        for ax, ay, an in actors:
            bx0, bx1, by0, by1 = actor_bounds(ax, ay, an, fs)
            if bx0 < 0 or by0 < 0 or bx1 > W or by1 > H:
                out += 1
                out_detail.append('参与者「%s」越出画布（头顶 y=%.0f，底 y=%.0f，画布高 %.0f）'
                                  % (an, by0, by1, H))

    overlap = 0
    for i in range(len(names)):
        a = nodes[names[i]]
        for j in range(i + 1, len(names)):
            b = nodes[names[j]]
            dx = abs(a.cx - b.cx) / (a.rx + b.rx)
            dy = abs(a.cy - b.cy) / (a.ry + b.ry)
            if dx < 1 and dy < 1 and (dx ** 2 + dy ** 2) < 1:
                overlap += 1

    crossing = 0
    cross_detail = []
    cross_sides = set()
    for x1, y1, x2, y2, allowed, side, desc in segments:
        L = math.hypot(x2 - x1, y2 - y1)
        if L < 1:
            continue
        steps = max(2, int(L / 3.0) + 1)
        hit = set()
        for s in range(1, steps):
            d = s / steps
            if d * L < 10 or (1 - d) * L < 10:
                continue
            x, y = x1 + (x2 - x1) * d, y1 + (y2 - y1) * d
            for nm in names:
                if nm in allowed or nm in hit:
                    continue
                if _inside(nodes[nm], x, y):
                    hit.add(nm)
                    crossing += 1
        for nm in hit:
            cross_detail.append('%s 穿过 %s' % (desc, nm))
            if side:
                cross_sides.add(side)

    actor_gap = 0
    for i in range(len(actors)):
        a = actors[i]
        for j in range(i + 1, len(actors)):
            b = actors[j]
            if abs(a[0] - b[0]) < 120 and abs(a[1] - b[1]) < 109.5:
                actor_gap += 1

    missing = [t for t in expect_texts if t not in joined]

    # 关系标签的白底衬不能压住任何连线 —— 压住了那条线就断一截，看着像图没画完。
    label_cover = 0
    label_cover_detail = []
    for box, txt in (label_boxes or []):
        for x1, y1, x2, y2, _allow, _side, desc in segments:
            if _box_hits_seg(box, (x1, y1, x2, y2)):
                label_cover += 1
                label_cover_detail.append('标签「%s」压住了 %s' % (txt, desc))
        for b in (box_avoid or []):
            if _box_hits_box(box, b):
                label_cover += 1
                label_cover_detail.append('标签「%s」压住了用例/边界框' % txt)
                break
    # 连线之间是否相交。UML 规范并不禁止交叉，因此这项只报数、不判失败；
    # 高发场景：同一侧有多个参与者，其中一个的目标用例区间被另一个完全包住。
    line_cross = 0
    lc_detail = []
    for i in range(len(segments)):
        for j in range(i + 1, len(segments)):
            if _seg_cross(segments[i], segments[j]):
                line_cross += 1
                lc_detail.append('%s × %s' % (segments[i][6], segments[j][6]))

    return {'overlap': overlap, 'crossing': crossing, 'out': out,
            'actor_gap': actor_gap, 'missing': len(missing),
            'label_cover': label_cover, 'line_cross': line_cross,
            '_missing_list': missing, '_crossing_list': cross_detail,
            '_out_list': out_detail, '_label_cover_list': label_cover_detail,
            '_crossing_sides': cross_sides, '_line_cross_list': lc_detail}


# ---------------------------------------------------------------- 主流程
def build(spec, opt, push_l=0.0, push_r=0.0):
    title = spec.get('system') or spec.get('title') or ''
    layout = opt.layout or spec.get('layout') or 'three-column'
    if layout not in ('three-column', 'both-sides'):
        sys.exit('layout 只支持 three-column / both-sides，收到：%s' % layout)

    fs = opt.font_size
    maxw = opt.wrap_width

    mains = []
    for u in spec.get('use_cases') or []:
        if isinstance(u, str):
            u = {'name': u}
        mains.append((u['name'], list(u.get('actors') or [])))

    actor_side = {}
    actor_order = []
    for a in spec.get('actors') or []:
        nm = a['name'] if isinstance(a, dict) else a
        if nm not in actor_order:
            actor_order.append(nm)
        actor_side[nm] = (a.get('side') if isinstance(a, dict) else None) or 'left'
    # 未在 actors 里显式声明、却在用例上出现过的，按出现顺序补到左侧
    for _, who in mains:
        for a in who:
            if a not in actor_order:
                actor_order.append(a)
                actor_side[a] = 'left'
    for _, who in mains:
        for a in who:
            if actor_side.get(a) not in ('left', 'right'):
                sys.exit('参与者的 side 只能是 left / right：%s' % a)

    nodes, main_names = {}, []
    for name, _ in mains:
        if name in nodes:
            sys.exit('用例重名：%s' % name)
        nodes[name] = Node(name, fs, maxw)
        main_names.append(name)
    if not main_names:
        sys.exit('spec 里至少要有一个 use_cases')

    relations = []
    for r in spec.get('relations') or []:
        src, dst = r['from'], r['to']
        kind = r.get('kind', 'include')
        if kind not in ('include', 'extend'):
            sys.exit('关系的 kind 只能是 include / extend：%s' % kind)
        relations.append((src, dst, kind))

    for src, dst, _ in relations:
        for x in (src, dst):
            if x not in nodes:
                nodes[x] = Node(x, fs, maxw)
    mains_set = set(main_names)
    extras = [n for n in nodes if n not in mains_set]

    # ---- 主用例列 ----
    use_x = 660.0 if layout == 'both-sides' else 480.0
    for i, name in enumerate(main_names):
        nodes[name].cx = use_x
        nodes[name].cy = YS + i * opt.gap_main

    # ---- 被包含 / 扩展用例：按依赖深度与挂靠位置排序右列 ----
    extras_set = set(extras)
    deps = {e: set() for e in extras}
    for src, dst, kind in relations:
        if kind == 'include' and dst in extras_set:
            deps[dst].add(src)
        if kind == 'extend' and src in extras_set:
            deps[src].add(dst)

    memo = {}

    def depth(e, stack=()):
        if e in memo:
            return memo[e]
        ds = [depth(d, stack + (e,)) for d in deps[e] if d in extras_set and d not in stack]
        memo[e] = 0 if not ds else 1 + max(ds)
        return memo[e]

    def base_y(e):
        ys = [nodes[d].cy for d in deps[e] if d not in extras_set]
        return sum(ys) / len(ys) if ys else -1e9

    prev, placed = -1e9, {}
    for e in sorted(extras, key=lambda e: (depth(e), base_y(e))):
        want = []
        my = [nodes[d].cy for d in deps[e] if d not in extras_set]
        ey = [placed[d] for d in deps[e] if d in placed]
        if my:
            want.append(sum(my) / len(my))
        if ey:
            want.append(max(ey) + opt.gap_extra)
        y = max(max(want) if want else YS, prev + opt.gap_extra)
        nodes[e].cy = y
        placed[e] = y
        prev = y

    ext_x = use_x + 365.0
    for e in extras:
        nodes[e].cx = ext_x

    # ---- 边界矩形：只包用例；参与者一律落在框外 ----
    pad = opt.box_pad
    rx0 = min(n.cx - n.rx for n in nodes.values()) - pad
    rx1 = max(n.cx + n.rx for n in nodes.values()) + pad
    by0 = min(n.cy - n.ry for n in nodes.values()) - 50.0
    by1 = max(n.cy + n.ry for n in nodes.values()) + pad

    # ---- 参与者横向坐标：必须在边界框之外 ----
    if layout == 'both-sides':
        left_x = max(80.0, min(170.0, rx0 - 150.0))
    else:
        left_x = max(80.0, min(108.0, rx0 - 150.0))
    right_x = rx1 + 150.0
    # 自检发现连线穿用例时，把「出问题那一侧」的参与者整体外推：扇形更平缓，不再擦过中间用例
    left_x -= push_l
    right_x += push_r

    # ---- 参与者纵向：先均分，间距不足则按最小间距撑开 ----
    span = (len(main_names) - 1) * opt.gap_main
    mid = YS + span / 2.0

    def spread(k):
        if k <= 0:
            return []
        if k == 1:
            return [mid]
        if span / (k + 1.0) < opt.min_actor_gap:
            start = mid - (k - 1) * opt.min_actor_gap / 2.0
            return [start + i * opt.min_actor_gap for i in range(k)]
        return [YS + span * (i + 1) / (k + 1.0) for i in range(k)]

    actor_pos = {}
    for side in ('left', 'right'):
        group = [a for a in actor_order if actor_side[a] == side]
        if not group:
            continue
        ys = spread(len(group))
        x = left_x if side == 'left' else right_x
        for a, y in zip(group, ys):
            actor_pos[a] = (x, y)

    if actor_pos:
        by1 = max(by1, max(y for _, y in actor_pos.values()) + 62)

    # ---- 纵向兜底：参与者按 min_actor_gap 撑开后可能顶到画布上沿之外，
    #      早期版本只兜了 by1（底边），by0（顶边）没有对应兜底，
    #      于是「用例少、参与者多」时第一个火柴人整个落在画布外，自检还报 out=0。
    #      这里把整张图（用例 + 参与者 + 边界框）整体下移到顶边留足 46px。
    if actor_pos:
        top_min = min([by0] + [actor_bounds(ax, ay, a, fs)[2]
                               for a, (ax, ay) in actor_pos.items()])
        if top_min < 46.0:
            dy = 46.0 - top_min
            for n in nodes.values():
                n.cy += dy
            for a in actor_pos:
                actor_pos[a] = (actor_pos[a][0], actor_pos[a][1] + dy)
            by0 += dy
            by1 += dy

    content_x0 = min([rx0] + [actor_bounds(ax, ay, a, fs)[0]
                              for a, (ax, ay) in actor_pos.items()])
    content_x1 = max([rx1] + [actor_bounds(ax, ay, a, fs)[1]
                              for a, (ax, ay) in actor_pos.items()])
    shift = 46.0 - content_x0 if content_x0 < 46.0 else 0.0
    if shift:
        for n in nodes.values():
            n.cx += shift
        for a in actor_pos:
            actor_pos[a] = (actor_pos[a][0] + shift, actor_pos[a][1])
        rx0 += shift
        rx1 += shift
        content_x1 += shift

    W = int(content_x1 + 46)
    H = int(by1 + 46)

    svg = Svg(W, H, opt.font)
    svg.add(rect(rx0, by0, rx1 - rx0, by1 - by0, sw=1.6))
    if title:
        svg.add(T(rx0 + 14, by0 + 26, title, fs, anchor='start', bold=True))

    segments = []

    # ---- 关联（实线，无箭头）：从参与者手部点射向椭圆边界 ----
    for name, who in mains:
        n = nodes[name]
        for a in who:
            ax, ay = actor_pos[a]
            side = 'left' if actor_side[a] == 'left' else 'right'
            hx, hy = actor_hand(ax, ay, side)
            px, py = edge_point(n, hx, hy)
            svg.add(line(hx, hy, px, py))
            segments.append((hx, hy, px, py, {name}, side, '%s→%s' % (a, name)))

    # ---- 包含 / 扩展（虚线 + 箭头），标签稍后统一摆放 ----
    rel_lines = []
    for src, dst, kind in relations:
        s, d = nodes[src], nodes[dst]
        p1 = edge_point(s, d.cx, d.cy)
        p2 = edge_point(d, s.cx, s.cy)
        svg.add(line(p1[0], p1[1], p2[0], p2[1], dash='7 5', marker=True))
        segments.append((p1[0], p1[1], p2[0], p2[1], {src, dst}, None, '%s→%s' % (src, dst)))
        rel_lines.append((p1, p2, '《%s》' % kind))

    for n in nodes.values():
        n.draw(svg)
    for a in actor_order:
        draw_actor(svg, actor_pos[a][0], actor_pos[a][1], a, fs)

    # ---- 标签：所有连线画完后再摆，保证白底衬不压住任何一条线 ----
    # 早期版本把标签钉在关系线中点、固定偏移，于是白底衬会盖住恰好从那里经过的
    # 关联线（实测压住 71px），那条线看起来断了一截。
    avoid_segs = [(s[0], s[1], s[2], s[3]) for s in segments]
    avoid_segs += [(rx0, by0, rx1, by0), (rx1, by0, rx1, by1),
                   (rx1, by1, rx0, by1), (rx0, by1, rx0, by0)]      # 边界框四条边
    avoid_boxes = [(n.cx - n.rx, n.cy - n.ry, n.rx * 2, n.ry * 2) for n in nodes.values()]
    label_boxes, placed = [], []
    for p1, p2, txt in rel_lines:
        box, _ = place_label(p1, p2, txt, avoid_segs, avoid_boxes, placed, W, H)
        placed.append(box)
        label_boxes.append((box, txt))
        label(svg, box[0] + box[2] / 2.0, box[1] + box[3] / 2.0, txt)

    out = svg.save(opt.out)

    # 写入 SVG 时 & < > 被转义成实体，这里必须反转义后再匹配，否则含这些字符的
    # 名称会被误报缺失（退出码 1，而图本身完全正确）。
    joined = html.unescape(
        ''.join(re.findall(r'<text[^>]*>(.*?)</text>', open(out, encoding='utf-8').read())))
    expect = [t for t in [title] if t]
    expect += [n.name for n in nodes.values()] + list(actor_order)
    actors_list = [(x, y, a) for a, (x, y) in actor_pos.items()]
    rep = _check(nodes, actors_list, segments, joined, expect,
                 canvas=(W, H, rx0, by0, rx1, by1), fs=fs,
                 label_boxes=label_boxes, box_avoid=avoid_boxes)
    return W, H, len(nodes), len(actor_order), rep


def main(argv=None):
    p = argparse.ArgumentParser(description='UML 用例图生成器（纯标准库）')
    p.add_argument('spec', help='JSON 描述文件')
    p.add_argument('-o', '--out', required=True, help='输出 SVG 路径')
    p.add_argument('--layout', choices=['three-column', 'both-sides'], default=None)
    p.add_argument('--gap-main', type=float, default=88.0, help='主用例行距，默认 88')
    p.add_argument('--gap-extra', type=float, default=78.0, help='被包含/扩展用例行距，默认 78')
    p.add_argument('--min-actor-gap', type=float, default=110.0, help='参与者最小间距，默认 110')
    p.add_argument('--font-size', type=int, default=14, help='用例文字字号，默认 14')
    p.add_argument('--wrap-width', type=float, default=168.0, help='用例自动换行宽度，默认 168')
    p.add_argument('--box-pad', type=float, default=80.0,
                   help='系统边界框到用例的内边距，默认 80（旧图用的是 75/52，要对齐可传 52）')
    p.add_argument('--font', default=None, help='覆盖 font-family')
    p.add_argument('--max-relax', type=int, default=3,
                   help='连线穿用例时自动外推参与者的重试次数，默认 3（0=不重试）')
    p.add_argument('--force', action='store_true',
                   help='自检不通过时把退出码压成 0（SVG 无论如何都已经写出，此开关不改变这一点）')
    p.add_argument('-q', '--quiet', action='store_true')
    opt = p.parse_args(argv)

    if not os.path.isfile(opt.spec):
        sys.exit('spec 不存在：%s' % opt.spec)
    try:
        spec = json.load(open(opt.spec, encoding='utf-8'))
    except Exception as e:
        sys.exit('spec 解析失败：%s' % e)

    d = os.path.dirname(os.path.abspath(opt.out))
    if d and not os.path.isdir(d):
        os.makedirs(d, exist_ok=True)

    step = 260.0
    W = H = ncase = nactor = 0
    rep = {}
    push_l = push_r = 0.0
    ok = False
    for attempt in range(max(0, opt.max_relax) + 1):
        if attempt:
            bad = rep.get('_crossing_sides') or set()
            if not bad:
                break
            if 'left' in bad:
                push_l += step
            if 'right' in bad:
                push_r += step
        W, H, ncase, nactor, rep = build(spec, opt, push_l, push_r)
        ok = (rep['overlap'] == 0 and rep['crossing'] == 0 and rep['out'] == 0
              and rep['actor_gap'] == 0 and rep['missing'] == 0
              and rep['label_cover'] == 0)
        if ok:
            break
    line = ('size=%dx%d cases=%d actors=%d overlap=%d crossing=%d out=%d actor_gap=%d '
            'missing=%d label_cover=%d line_cross=%d'
            % (W, H, ncase, nactor, rep['overlap'], rep['crossing'], rep['out'],
               rep['actor_gap'], rep['missing'], rep['label_cover'], rep['line_cross']))
    if push_l or push_r:
        line += ' push=(%.0f,%.0f)' % (push_l, push_r)
    print(line + ' -> %s' % ('OK' if ok else 'FAIL'))
    if not opt.quiet and rep['_missing_list']:
        print('  缺失文字：%s' % rep['_missing_list'])
    if not opt.quiet and rep.get('_out_list'):
        print('  越出画布：%s' % '；'.join(rep['_out_list']))
    if not opt.quiet and rep.get('_label_cover_list'):
        print('  标签压住连线：%s' % '；'.join(rep['_label_cover_list']))
    if not opt.quiet and rep['_crossing_list']:
        print('  连线穿过无关用例：%s' % '；'.join(rep['_crossing_list']))
    if not opt.quiet and rep['_line_cross_list']:
        print('  连线之间交叉（提示，不算失败）：%s' % '；'.join(rep['_line_cross_list']))
        print('  想消除：把「目标用例大多被另一参与者包住」的那个参与者换到另一侧（side）。')
    print('SVG ->', opt.out)
    if not ok and not opt.force:
        sys.exit(1)


if __name__ == '__main__':
    main()
