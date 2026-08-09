# -*- coding: utf-8 -*-
"""Generate a 2-page project-breakdown PPT for the Code2Wiki project."""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

# ---------- palette ----------
PRIMARY = RGBColor(0x1F, 0x4E, 0x79)   # deep academic blue
ACCENT  = RGBColor(0x2E, 0x75, 0xB6)   # lighter blue
LIGHT   = RGBColor(0xE8, 0xF0, 0xF8)   # light blue fill
LIGHT2  = RGBColor(0xF3, 0xF7, 0xFB)
GRAY    = RGBColor(0x59, 0x59, 0x59)
DARK    = RGBColor(0x26, 0x26, 0x26)
WHITE   = RGBColor(0xFF, 0xFF, 0xFF)
GOLD    = RGBColor(0xC5, 0x8A, 0x00)
FONT = "Microsoft YaHei"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
SW, SH = 13.333, 7.5


def slide():
    return prs.slides.add_slide(BLANK)


def set_font(run, size, bold=False, color=DARK, italic=False):
    f = run.font
    f.name = FONT
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn('a:ea'))
    if ea is None:
        ea = rPr.makeelement(qn('a:ea'), {})
        rPr.append(ea)
    ea.set('typeface', FONT)


def rect(s, x, y, w, h, fill=LIGHT, line=None, shape=MSO_SHAPE.RECTANGLE):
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


def text(s, x, y, w, h, runs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, space_after=4, line_spacing=1.0):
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


def title_bar(s, title, subtitle=None, page_no=None):
    rect(s, 0, 0, SW, 0.16, fill=PRIMARY)
    rect(s, 0.55, 0.56, 0.16, 0.46, fill=ACCENT)
    text(s, 0.88, 0.52, 9.5, 0.6, [[(title, 23, True, PRIMARY)]])
    if subtitle:
        text(s, 0.90, 1.02, 11.5, 0.35, [[(subtitle, 12, False, GRAY)]])
    if page_no is not None:
        text(s, 12.35, 0.62, 0.7, 0.4, [[(str(page_no), 12, True, ACCENT)]], align=PP_ALIGN.RIGHT)
    rect(s, 0.55, 1.44, 12.23, 0.02, fill=RGBColor(0xCB, 0xD8, 0xE8))


def footer(s, txt):
    rect(s, 0.55, 7.10, 12.23, 0.012, fill=RGBColor(0xCB, 0xD8, 0xE8))
    text(s, 0.55, 7.16, 10.0, 0.3, [[(txt, 9, False, GRAY)]])
    text(s, 11.0, 7.16, 1.78, 0.3, [[("Code2Wiki · 项目拆解", 9, False, GRAY)]], align=PP_ALIGN.RIGHT)


# =====================================================================
# PAGE 1 — Project breakdown: positioning, pipeline, outputs
# =====================================================================
s = slide()
rect(s, 0, 0, SW, 0.30, fill=PRIMARY)
rect(s, 0, 7.20, SW, 0.30, fill=PRIMARY)

title_bar(s, "Code2Wiki：本地代码仓库自动化文档生成系统",
          "静态分析驱动的“代码 → 事实 → 文档”全自动流水线", 1)

# info band: 3 cards
cards = [
    ("项目定位", "将任意 Python/FastAPI 仓库自动转化为结构化审计事实、单文档 Code2Doc 与多页面 Code2Wiki，一键生成项目文档"),
    ("核心思想", "事实层与生成层分离：AST 静态分析建立可审计 JSON 事实，LLM 仅基于 scoped 输入组织行文，杜绝幻觉"),
    ("技术路线", "Python ≥3.11 · 标准库 ast · FastAPI · DeepSeek / Qwen 双 LLM · 无 API Key 静态降级"),
]
cw, gap = 3.83, 0.25
x0 = 0.9
for i, (t, d) in enumerate(cards):
    x = x0 + i * (cw + gap)
    rect(s, x, 1.66, cw, 1.06, fill=LIGHT2, line=RGBColor(0xB9, 0xCC, 0xE4), shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    rect(s, x + 0.22, 1.84, 0.07, 0.30, fill=ACCENT)
    text(s, x + 0.42, 1.80, cw - 0.66, 0.35, [[(t, 13, True, PRIMARY)]])
    text(s, x + 0.22, 2.18, cw - 0.44, 0.50, [[(d, 9.5, False, DARK)]], line_spacing=1.05)

# pipeline: 5 stages
steps = [
    ("① 仓库扫描", "scanner.py\n文件清单 · 语言识别\nsha256 去重"),
    ("② AST 解析", "parser.py\n符号 · 路由 · 导入\n函数引用 + 置信度"),
    ("③ 事实聚合", "repo_map · graph\n技术栈识别\n模块关系图(带证据)"),
    ("④ LLM 生成", "scoped 输入裁剪\n受约束系统提示词\nDeepSeek / Qwen"),
    ("⑤ 产物输出", "final 单文档\nwiki 知识库\n质量检查 · run.json"),
]
bw, bh, gap2 = 2.20, 1.78, 0.25
y0 = 3.02
for i, (t, d) in enumerate(steps):
    x = x0 + i * (bw + gap2)
    rect(s, x, y0, bw, bh, fill=LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    rect(s, x, y0, bw, 0.40, fill=PRIMARY, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    rect(s, x, y0 + 0.20, bw, 0.20, fill=PRIMARY)
    text(s, x + 0.1, y0 + 0.03, bw - 0.2, 0.34, [[(t, 12, True, WHITE)]], align=PP_ALIGN.CENTER)
    text(s, x + 0.14, y0 + 0.52, bw - 0.28, bh - 0.58, [[(ln, 9.5, False, DARK)] for ln in d.split("\n")], line_spacing=1.1)
    if i < len(steps) - 1:
        ar = rect(s, x + bw - 0.02, y0 + bh / 2 - 0.11, gap2 + 0.05, 0.22, fill=ACCENT, shape=MSO_SHAPE.RIGHT_ARROW)
        ar.adjustments[0] = 0.55

# lower: three output layers
layers = [
    ("intermediate/ · 事实层（审计用）", "11 类 JSON 元数据：符号、路由、导入、函数引用、模块关系图、LLM 输入输出，全部落盘可追溯"),
    ("final/ · 单文档（阅读用）", "index / repository_analysis / architecture / api_reference / dependencies / modules，兼容传统 Code2Doc"),
    ("wiki/ · 知识库（阅读用）", "先 LLM 规划页面结构，再逐页 scoped 生成；overview / api / modules 等页面 + 导航 index"),
]
lw, lgap = 3.83, 0.25
for i, (t, d) in enumerate(layers):
    x = x0 + i * (lw + lgap)
    rect(s, x, 5.16, lw, 1.66, fill=WHITE, line=RGBColor(0xB9, 0xCC, 0xE4), shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    rect(s, x, 5.16, lw, 0.07, fill=ACCENT)
    text(s, x + 0.24, 5.38, lw - 0.48, 0.35, [[(t, 12.5, True, PRIMARY)]])
    text(s, x + 0.24, 5.78, lw - 0.48, 1.0, [[(d, 9.5, False, DARK)]], line_spacing=1.1)

footer(s, "原则：事实与解释分离 · Scoped Input 控制成本 · 无 API Key 自动静态降级")

# =====================================================================
# PAGE 2 — Implementation & experimental results
# =====================================================================
s = slide()
title_bar(s, "核心实现与实验成果",
          "15 个核心模块 · 样例仓库 CodeTest/CloudServer 全流程验证", 2)

# left: module table
mods = [
    ("parser.py", "AST 解析：符号 / 路由 / 导入 / 函数引用（置信度分级）"),
    ("graph.py", "模块关系图：import 边 + 函数调用边，均带 file:line 证据"),
    ("generator.py", "中间产物写出 + final 单文档生成（LLM / 静态双通道）"),
    ("wiki_planner / wiki_generator", "Wiki 结构规划 → 逐页 scoped 生成 → 导航 index"),
    ("llm.py / prompts.py", "纯标准库 OpenAI 兼容客户端，DeepSeek / Qwen 双提供商"),
    ("quality.py", "Markdown 质量检查：标题 / Evidence / 非自包含表达 / 未知标记"),
]
text(s, 0.55, 1.66, 6.6, 0.35, [[("核心模块（15 个 .py · 约 2200 行）", 13.5, True, PRIMARY)]])
row_h, col_w = 0.62, 6.6
y = 2.06
for i, (name, desc) in enumerate(mods):
    yy = y + i * row_h
    if i % 2 == 0:
        rect(s, 0.55, yy, col_w, row_h - 0.04, fill=LIGHT2)
    text(s, 0.70, yy + 0.06, 1.95, 0.5, [[(name, 9.5, True, PRIMARY)]])
    text(s, 2.75, yy + 0.06, 4.30, 0.55, [[(desc, 9, False, DARK)]], line_spacing=1.0)

# bottom-left: takeaway bar
rect(s, 0.55, 5.88, 6.6, 1.05, fill=PRIMARY, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
text(s, 0.85, 6.04, 6.0, 0.8,
     [[("一键执行：", 12, True, WHITE), ("python -m code2doc_mvp.cli analyze <repo> -o <out>", 11.5, True, RGBColor(0xE8, 0xC0, 0x60))],
      [("覆盖中间审计 / 单文档 / Wiki 三种形态，开箱即用（version 0.1.0）", 10, False, RGBColor(0xE3, 0xEC, 0xF5))]],
     line_spacing=1.12, space_after=5)

# right: experiment stats
text(s, 7.5, 1.66, 5.3, 0.35, [[("样例验证：CodeTest / CloudServer", 13.5, True, PRIMARY)]])
stats = [("28", "扫描文件数"), ("327", "AST 符号数"), ("2104", "函数引用数"), ("100", "质量检查均分")]
cw2, ch2, gap3 = 2.55, 0.92, 0.16
for i, (num, lab) in enumerate(stats):
    x = 7.5 + (i % 2) * (cw2 + gap3)
    yy = 2.06 + (i // 2) * (ch2 + gap3)
    rect(s, x, yy, cw2, ch2, fill=LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, x + 0.15, yy + 0.08, cw2 - 0.3, 0.45, [[(num, 24, True, PRIMARY)]], align=PP_ALIGN.CENTER)
    text(s, x + 0.15, yy + 0.55, cw2 - 0.3, 0.3, [[(lab, 10, False, GRAY)]], align=PP_ALIGN.CENTER)

# pipeline result
rect(s, 7.5, 4.14, 5.28, 1.02, fill=LIGHT2, line=RGBColor(0xB9, 0xCC, 0xE4), shape=MSO_SHAPE.ROUNDED_RECTANGLE)
text(s, 7.72, 4.26, 4.85, 0.3, [[("流水线端到端运行结果", 11.5, True, PRIMARY)]])
text(s, 7.72, 4.58, 4.85, 0.55,
     [[("6 条路由 · 318 导入 · final 6 份文档 + wiki 6 页全部生成", 9.5, False, DARK)],
      [("LLM 状态 generated · 质量检查 6 份文档全部 100 分", 9.5, False, DARK)]],
     line_spacing=1.1, space_after=3)

# right-bottom: conclusions
text(s, 7.5, 5.36, 5.3, 0.3, [[("结论与展望", 13.5, True, PRIMARY)]])
concl = [
    "事实与生成分离有效抑制 LLM 幻觉，关键结论可溯源至 file:line",
    "后续：非 Python 语言支持 · wiki 质量检查 · 异步任务化",
]
text(s, 7.52, 5.74, 5.3, 0.9, [[("•  ", 10, True, ACCENT), (c, 10, False, DARK)] for c in concl],
     space_after=6, line_spacing=1.05)

footer(s, "数据来源：CodeTest/Docs/run.json · 质量检查 6 份文档全部 100 分")

prs.save(r"C:\Users\23237\Desktop\Code2Wiki\reports\Code2Wiki_项目拆解.pptx")
print("SAVED OK")
