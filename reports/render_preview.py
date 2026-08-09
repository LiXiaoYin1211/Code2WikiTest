# -*- coding: utf-8 -*-
"""Render a pixel-approximation of the PPTX slides with PIL for layout QA."""
import sys
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.util import Emu

SCALE = 96.0 / 914400.0  # EMU -> px at 96dpi
FONT_PATH = r"C:\Windows\Fonts\msyh.ttc"

def px(v):  # EMU -> px
    return int(round(v * SCALE))

prs = Presentation(r"C:\Users\23237\Desktop\Code2Wiki\Code2Wiki_项目拆解【修改版】.pptx")
SW, SH = px(prs.slide_width), px(prs.slide_height)

font_cache = {}
def get_font(size_pt, bold):
    key = (int(size_pt), bold)
    if key not in font_cache:
        try:
            font_cache[key] = ImageFont.truetype(FONT_PATH, int(round(size_pt * 96 / 72)))
        except Exception:
            font_cache[key] = ImageFont.load_default()
    return font_cache[key]

def wrap(draw, text, font, max_w):
    if not text:
        return [""]
    lines = []
    for raw_line in text.split("\n"):
        cur = ""
        for ch in raw_line:
            trial = cur + ch
            if draw.textlength(trial, font=font) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = ch
        lines.append(cur)
    return lines

def hexrgb(c):
    return (c[0], c[1], c[2])

for idx, slide in enumerate(prs.slides, 1):
    img = Image.new("RGB", (SW, SH), "white")
    d = ImageDraw.Draw(img)
    # draw shapes: fills first, then text
    for sh in slide.shapes:
        x, y = px(sh.left), px(sh.top)
        w, h = px(sh.width), px(sh.height)
        fill = None
        try:
            if sh.fill.type is not None and str(sh.fill.type).endswith('SOLID (1)'):
                fill = hexrgb(sh.fill.fore_color.rgb)
        except Exception:
            pass
        if fill:
            d.rectangle([x, y, x + w, y + h], fill=fill)
        try:
            ln = sh.line
            if str(ln.fill.type) == "MSO_FILL_TYPE.SOLID (1)":
                lc = hexrgb(ln.color.rgb)
                d.rectangle([x, y, x + w, y + h], outline=lc, width=1)
        except Exception:
            pass
    # text on top
    for sh in slide.shapes:
        if not sh.has_text_frame:
            continue
        tf = sh.text_frame
        x, y = px(sh.left), px(sh.top)
        w = px(sh.width)
        ty = y + px(10000)  # margin ~ 1px
        for para in tf.paragraphs:
            runs = [r for r in para.runs if r.text]
            if not runs:
                ty += px((para.space_after or 0) * 12700) + 8
                continue
            size = max((r.font.size.pt if r.font.size else 12) for r in runs)
            bold = any(r.font.bold for r in runs)
            color = (38, 38, 38)
            for r in runs:
                if r.font.color and r.font.color.type is not None:
                    color = hexrgb(r.font.color.rgb)
                    break
            font = get_font(size, bold)
            txt = "".join(r.text for r in runs)
            lines = wrap(d, txt, font, w - 4)
            for ln_txt in lines:
                d.text((x + 2, ty), ln_txt, font=font, fill=color)
                ty += int(round(size * 96 / 72 * 1.15))
            ty += px((para.space_after or 0) * 12700) + 8
    img.save(rf"C:\Users\23237\Desktop\Code2Wiki\reports\_preview_slide{idx}.png")
    print(f"rendered slide {idx} -> {SW}x{SH}")
print("DONE")
