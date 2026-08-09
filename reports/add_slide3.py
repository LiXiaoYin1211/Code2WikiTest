# -*- coding: utf-8 -*-
"""Append a 1-page 'Code2Wiki strategy optimization' slide to the existing PPT."""
import shutil
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

PRIMARY = RGBColor(0x1F, 0x4E, 0x79)
ACCENT  = RGBColor(0x2E, 0x75, 0xB6)
LIGHT   = RGBColor(0xE8, 0xF0, 0xF8)
LIGHT2  = RGBColor(0xF3, 0xF7, 0xFB)
GRAY    = RGBColor(0x59, 0x59, 0x59)
DARK    = RGBColor(0x26, 0x26, 0x26)
WHITE   = RGBColor(0xFF, 0xFF, 0xFF)
GOLD    = RGBColor(0xC5, 0x8A, 0x00)
BORDER  = RGBColor(0xB9, 0xCC, 0xE4)
FONT = "Microsoft YaHei"

SRC = r"C:\Users\23237\Desktop\Code2Wiki\Code2Wiki_项目拆解【修改版】.pptx"
BAK = r"C:\Users\23237\AppData\Local\Temp\Code2Wiki_项目拆解【修改版】_bak.pptx"
shutil.copy2(SRC, BAK)

prs = Presentation(SRC)
SW, SH = prs.slide_width, prs.slide_height
BLANK = prs.slide_layouts[6]
s = prs.slides.add_slide(BLANK)


def set_font(run, size, bold=False, color=DARK):
    f = run.font
    f.name = FONT
    f.size = Pt(size)
    f.bold = bold
    f.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn('a:ea'))
    if ea is None:
        ea = rPr.makeelement(qn('a:ea'), {})
        rPr.append(ea)
    ea.set('typeface', FONT)


def rect(x, y, w, h, fill=LIGHT, line=None, shape=MSO_SHAPE.RECTANGLE):
    sp = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        sp.fill.background()
    else:
        sp.fill.solid()
        sp.fill.fore_color.rgb = fill
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = line
        sp.line.width = Pt(0.75)
    sp.shadow.inherit = False
    return sp


def text(x, y, w, h, runs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, space_after=4, line_spacing=1.0):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, para in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        if line_spacing:
            p.line_spacing = line_spacing
        for (t, size, bold, color) in para:
            r = p.add_run()
            r.text = t
            set_font(r, size, bold, color)
    return tb


# ---- title bar (matches existing slides) ----
rect(0, 0, 13.333, 0.16, fill=PRIMARY)
rect(0.55, 0.56, 0.16, 0.46, fill=ACCENT)
text(0.88, 0.52, 9.5, 0.6, [[("Code2Wiki 策略优化方向", 26, True, PRIMARY)]])
text(0.90, 1.02, 11.5, 0.35, [[("立足当下：从「AST 检索 + 知识构建」走向「检索增强 / Agent 驱动」", 13, False, GRAY)]])
text(12.35, 0.62, 0.7, 0.4, [[("3", 12, True, ACCENT)]], align=PP_ALIGN.RIGHT)
rect(0.55, 1.44, 12.23, 0.02, fill=RGBColor(0xCB, 0xD8, 0xE8))

# ---- LEFT column: current state + two optimization directions ----
def card(x, y, w, h, title, body, accent=ACCENT, tcolor=PRIMARY):
    rect(x, y, w, h, fill=LIGHT2, line=BORDER, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    rect(x + 0.22, y + 0.22, 0.07, 0.30, fill=accent)
    text(x + 0.42, y + 0.18, w - 0.6, 0.35, [[(title, 13.5, True, tcolor)]])
    text(x + 0.24, y + 0.56, w - 0.48, h - 0.66, [[(ln, 10.5, False, DARK)] for ln in body], line_spacing=1.08, space_after=3)

card(0.55, 1.66, 6.6, 1.30,
     "现状 · AST 检索 + 知识构建",
     ["静态分析（扫描/AST/图谱）→ 事实层 JSON → scoped 输入驱动 LLM 生成",
      "优势：确定性强、可审计、零幻觉；  局限：一次性静态快照，无搜索 / 执行 / 迭代探索"],
     accent=ACCENT)

card(0.55, 3.10, 6.6, 1.62,
     "优化 A · 检索增强生成（策略二 + 策略三）",
     ["将「持续搜索 / 分层探索」与 AST 知识结合：生成模块文档各章节时，",
      "把相关搜索结果注入 LLM Context（如按需检索「模块 X 被谁调用」的证据）",
      "由静态一次生成 → 面向文档内容的按需检索注入，上下文更精准"],
     accent=GOLD, tcolor=RGBColor(0x85, 0x4F, 0x0B))

card(0.55, 4.86, 6.6, 1.62,
     "优化 B · Agent 驱动（工具化执行）",
     ["以 Agent 替代静态 LLM 调用：赋予 代码搜索 / 文件读取 / 命令执行 等工具",
      "搜索与执行（测试、构建）结果作为上下文注入 Agent Context，迭代式完成文档",
      "类似 RepoAgent 分层探索 + CodeGraph 图谱查询的融合方案"],
     accent=GOLD, tcolor=RGBColor(0x85, 0x4F, 0x0B))

# ---- RIGHT column: evolution path + expected gains ----
text(7.5, 1.66, 5.3, 0.35, [[("演进路径", 13.5, True, PRIMARY)]])
steps = ["当前\n静态流水线", "阶段 1\n检索增强注入", "阶段 2\nAgent 工具化"]
bw, bh, gap = 1.66, 1.05, 0.12
x0 = 7.5
for i, st in enumerate(steps):
    x = x0 + i * (bw + gap)
    rect(x, 2.06, bw, bh, fill=LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    lines = st.split("\n")
    text(x + 0.08, 2.20, bw - 0.16, 0.35, [[(lines[0], 11.5, True, PRIMARY)]], align=PP_ALIGN.CENTER)
    text(x + 0.08, 2.55, bw - 0.16, 0.35, [[(lines[1], 9.5, False, GRAY)]], align=PP_ALIGN.CENTER)
    if i < 2:
        ar = rect(x + bw - 0.01, 2.06 + bh / 2 - 0.09, gap + 0.04, 0.18, fill=ACCENT, shape=MSO_SHAPE.RIGHT_ARROW)
        ar.adjustments[0] = 0.55

rect(7.5, 3.30, 5.28, 2.18, fill=LIGHT2, line=BORDER, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
text(7.72, 3.46, 4.85, 0.35, [[("预期收益", 13.5, True, PRIMARY)]])
gains = [
    "上下文更精准：按需检索注入，替代一次性喂入",
    "动态验证：执行测试 / 构建，结果回填文档",
    "大仓库可扩展：分层探索 + 持续搜索兜底",
    "事实层底座不变：可审计性与零幻觉能力保留",
]
text(7.74, 3.88, 4.85, 1.5, [[("•  ", 10.5, True, GOLD), (g, 10.5, False, DARK)] for g in gains], space_after=6, line_spacing=1.05)

# ---- bottom conclusion bar ----
rect(0.55, 5.95, 12.23, 0.92, fill=PRIMARY, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
text(0.85, 6.09, 11.7, 0.7,
     [[("核心观点：", 12.5, True, WHITE),
       ("在可审计事实层之上叠加「检索注入」与「Agent 工具执行」，是 Code2Wiki 最有代表性的两条扩展路径 —— 检索补足上下文，Agent 补足行动力。", 12, False, RGBColor(0xE3, 0xEC, 0xF5))]],
     line_spacing=1.1)

# ---- footnote ----
text(0.55, 7.12, 9.0, 0.3, [[("参考：《方案扩展.md》策略二「LLM 分层探索」与策略三「持续搜索」 · 2026-08", 9, False, GRAY)]])

prs.save(SRC)
print("SAVED OK ->", SRC)
