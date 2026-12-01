import json
import math
import os
import random
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zid_presentation_watermark_finder import stamp_pptx

W, H = 13.333, 7.5
EMU = 914400
PX = 1920 / W

THEMES = {
    "space": {"bg": [[(10, 8, 30), (70, 30, 110), (160, 60, 150)], [(8, 10, 32), (40, 40, 120), (110, 70, 170)]], "section": [(20, 6, 4), (150, 50, 10), (250, 150, 60)], "stars": True, "accent": "F2C14E", "orbs": ["FF9A3C", "4F8FE8", "C9A27A", "8BD3E6", "E46A4C", "B9B0D8"]},
    "ember": {"bg": [[(20, 6, 4), (120, 40, 12), (230, 120, 40)], [(16, 6, 10), (110, 30, 30), (220, 100, 60)]], "section": [(10, 6, 24), (90, 30, 100), (200, 80, 140)], "stars": True, "accent": "FFD27A", "orbs": ["FFB547", "FF6B4A", "FFE08A", "C4502E"]},
    "ocean": {"bg": [[(2, 14, 28), (10, 60, 100), (40, 150, 170)], [(4, 12, 30), (20, 50, 110), (60, 130, 190)]], "section": [(2, 20, 30), (10, 90, 110), (90, 200, 200)], "stars": False, "accent": "7FE3D4", "orbs": ["3FB6D9", "1E6FA8", "8FE3C8", "F2C14E"]},
    "forest": {"bg": [[(6, 16, 10), (24, 70, 40), (90, 150, 80)], [(8, 18, 14), (30, 80, 60), (120, 170, 110)]], "section": [(12, 20, 8), (70, 100, 30), (190, 200, 90)], "stars": False, "accent": "E8D27A", "orbs": ["6BBF59", "2F8F5B", "D9C25A", "A8742E"]},
    "sunset": {"bg": [[(28, 8, 30), (150, 40, 90), (250, 140, 90)], [(30, 10, 40), (120, 40, 120), (240, 120, 120)]], "section": [(20, 8, 40), (100, 40, 140), (250, 160, 110)], "stars": False, "accent": "FFE0A3", "orbs": ["FF8A5C", "FFC15E", "D45A8A", "7A5BD8"]},
    "night": {"bg": [[(6, 7, 9), (18, 22, 32), (40, 56, 80)], [(6, 7, 9), (14, 20, 34), (36, 60, 96)]], "section": [(6, 7, 9), (20, 40, 64), (91, 156, 214)], "stars": False, "accent": "9CC8EF", "orbs": ["5B9CD6", "BFE0FF", "3D6690", "F3F2EE"]},
}

AR_DIGITS = str.maketrans("0123456789.%", "٠١٢٣٤٥٦٧٨٩٫٪")


def rgb(h):
    h = h.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def noise(w, h, rng, octaves=6):
    out = np.zeros((h, w), np.float32)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        s = 2 ** (o + 2)
        g = rng.random((s * h // w + 2, s + 2)).astype(np.float32)
        img = Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        out += np.asarray(img, np.float32) / 255 * amp
        total += amp
        amp *= 0.55
    out /= total
    return (out - out.min()) / (out.max() - out.min() + 1e-6)


def background(palette, seed, stars, path, glow=None):
    w, h = 1920, 1080
    rng = np.random.default_rng(seed)
    n = noise(w // 2, h // 2, rng)
    n2 = noise(w // 2, h // 2, rng, 5)
    yy, xx = np.mgrid[0:h // 2, 0:w // 2]
    cx, cy = rng.uniform(0.25, 0.75) * w / 2, rng.uniform(0.3, 0.7) * h / 2
    d = np.sqrt(((xx - cx) / (w / 2)) ** 2 + ((yy - cy) / (h / 2)) ** 2)
    cloud = np.clip((n * 0.75 + n2 * 0.45) - d * 0.9, 0, 1) ** 1.6
    c0, c1, c2 = [np.array(c, np.float32) for c in palette]
    t = np.clip(cloud * 1.8, 0, 1)[..., None]
    col = c0 * (1 - t) + c1 * t
    hi = np.clip(cloud * 2.6 - 1.2, 0, 1)[..., None]
    col = col * (1 - hi) + c2 * hi
    img = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    if stars:
        layer = Image.new("RGB", (w, h))
        dr = ImageDraw.Draw(layer)
        r = random.Random(seed)
        for _ in range(1400):
            x, y, b = r.random() * w, r.random() * h, r.random() ** 3
            s = 0.6 + b * 1.6
            v = int(120 + b * 135)
            dr.ellipse([x - s, y - s, x + s, y + s], fill=(v, v, min(255, v + 20)))
        soft = layer.filter(ImageFilter.GaussianBlur(2.2))
        img = Image.fromarray(np.clip(np.asarray(img, np.int32) + np.asarray(layer, np.int32) + np.asarray(soft, np.int32), 0, 255).astype(np.uint8))
    if glow:
        gx, gy, gc = glow
        g = Image.new("RGB", (w, h))
        ImageDraw.Draw(g).ellipse([gx * w - 260, gy * h - 260, gx * w + 260, gy * h + 260], fill=gc)
        g = g.filter(ImageFilter.GaussianBlur(140))
        img = Image.fromarray(np.clip(np.asarray(img, np.int32) + np.asarray(g, np.int32), 0, 255).astype(np.uint8))
    vig = np.clip(1.15 - np.sqrt(((np.mgrid[0:h, 0:w][1] - w / 2) / (w * 0.75)) ** 2 + ((np.mgrid[0:h, 0:w][0] - h / 2) / (h * 0.8)) ** 2), 0.35, 1)
    img = Image.fromarray((np.asarray(img, np.float32) * vig[..., None]).astype(np.uint8))
    img.save(path, quality=88)


def orb(color, path, kind="planet", seed=0, size=640):
    s = size
    c = np.array([int(color[i:i + 2], 16) for i in (0, 2, 4)], np.float32)
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    r = s * 0.34
    dx, dy = (xx - s / 2) / r, (yy - s / 2) / r
    d2 = dx ** 2 + dy ** 2
    inside = d2 <= 1
    z = np.sqrt(np.clip(1 - d2, 0, 1))
    if kind == "sun":
        tex = noise(s, s, rng, 5)
        shade = 0.85 + 0.35 * z + 0.25 * (tex - 0.5)
        body = np.clip(c[None, None] * shade[..., None] + 60 * z[..., None], 0, 255)
        alpha = inside * 255.0
        halo = np.clip(1.6 - np.sqrt(d2), 0, 1) ** 2.2 * 255
        a = np.maximum(alpha, halo * 0.85)
        glowc = np.clip(c + 40, 0, 255)
        rgbimg = np.where(inside[..., None], body, glowc[None, None] * np.ones_like(body))
    else:
        tex = noise(s, s, rng, 4)
        bands = 0.5 + 0.5 * np.sin(dy * rng.uniform(5, 11) + tex * 3)
        light = np.clip(dx * -0.45 + dy * -0.55 + z * 0.9, 0, 1.2)
        shade = (0.25 + 0.85 * light) * (0.82 + 0.3 * bands * 0.6 + 0.2 * (tex - 0.5))
        body = np.clip(c[None, None] * shade[..., None], 0, 255)
        rim = np.clip((np.sqrt(d2) - 0.9) * 10, 0, 1)
        body = body * (1 - rim[..., None] * 0.4) + np.array([170, 200, 255]) * rim[..., None] * 0.4
        alpha = inside * 255.0
        halo = np.clip(1.18 - np.sqrt(d2), 0, 0.18) / 0.18 * 70 * (~inside)
        a = np.maximum(alpha, halo)
        rgbimg = np.where(inside[..., None], body, np.array([150, 180, 255])[None, None] * np.ones_like(body))
    img = Image.fromarray(np.dstack([rgbimg, a]).astype(np.uint8), "RGBA")
    if kind == "ringed":
        ring = Image.new("RGBA", (s, s))
        dr = ImageDraw.Draw(ring)
        for k in range(10):
            rr = r * (1.35 + k * 0.05)
            dr.ellipse([s / 2 - rr, s / 2 - rr * 0.28, s / 2 + rr, s / 2 + rr * 0.28], outline=tuple(int(v) for v in np.clip(c * 0.9 + 40, 0, 255)) + (150 - k * 10,), width=3)
        front = Image.new("RGBA", (s, s))
        front.paste(ring.crop((0, s // 2, s, s)), (0, s // 2))
        back = Image.new("RGBA", (s, s))
        back.paste(ring.crop((0, 0, s, s // 2)), (0, 0))
        img = Image.alpha_composite(Image.alpha_composite(back, img), front)
    img.save(path)


class Deck:
    def __init__(self, spec, out):
        self.spec = spec
        self.out = out
        self.theme = THEMES.get(spec.get("theme", "space"), THEMES["space"])
        self.accent = spec.get("accent", self.theme["accent"])
        self.rtl = spec.get("direction", "rtl" if spec.get("language", "en").startswith("ar") else "ltr") == "rtl"
        self.ar_digits = spec.get("arabic_digits", self.rtl)
        self.font = spec.get("font", "Arial" if self.rtl else "Segoe UI")
        self.tmp = tempfile.mkdtemp()
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Emu(int(W * EMU)), Emu(int(H * EMU))
        self.seed = spec.get("seed", 7)
        self.n = 0
        self.heroes = {}

    def num(self, t):
        return t.translate(AR_DIGITS) if self.ar_digits else t

    def x(self, left, width):
        return W - left - width if self.rtl else left

    def img(self, name):
        return os.path.join(self.tmp, name)

    def new_slide(self, kind, notes=None):
        self.n += 1
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        palette = self.theme["section"] if kind == "section" else self.theme["bg"][self.n % len(self.theme["bg"])]
        glow = None
        if kind in ("title", "section", "closing"):
            glow = ((0.22 if self.rtl else 0.78), 0.45, tuple(int(v) for v in np.clip(np.array(palette[2]) * 0.9, 0, 255)))
        p = self.img(f"bg{self.n}.jpg")
        background(palette, self.seed * 100 + self.n, self.theme["stars"], p, glow)
        pic = s.shapes.add_picture(p, 0, 0, self.prs.slide_width, self.prs.slide_height)
        pic.name = "Background"
        if notes:
            s.notes_slide.notes_text_frame.text = notes
        s._anims = []
        return s

    def text(self, s, left, top, width, height, text, size, color="FFFFFF", bold=False, align=None, anchor=MSO_ANCHOR.TOP, build=True, name=None, spacing=1.1, fx="up"):
        tb = s.shapes.add_textbox(Emu(int(self.x(left, width) * EMU)), Emu(int(top * EMU)), Emu(int(width * EMU)), Emu(int(height * EMU)))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = anchor
        for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
            setattr(tf, m, 0)
        lines = text if isinstance(text, list) else [text]
        for i, line in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = align if align is not None else (PP_ALIGN.RIGHT if self.rtl else PP_ALIGN.LEFT)
            p.line_spacing = spacing
            if self.rtl:
                p._p.get_or_add_pPr().set("rtl", "1")
            r = p.add_run()
            r.text = self.num(line)
            f = r.font
            f.size = Pt(size)
            f.bold = bold
            f.color.rgb = rgb(color)
            f.name = self.font
            rpr = r._r.get_or_add_rPr()
            for tag in ("a:cs", "a:ea"):
                el = rpr.find(qn(tag))
                if el is None:
                    el = etree.SubElement(rpr, qn(tag))
                el.set("typeface", self.font)
            if self.rtl:
                rpr.set("lang", self.spec.get("language", "ar-SA"))
        if name:
            tb.name = name
        if build:
            s._anims.append((tb.shape_id, fx))
        return tb

    def bullets(self, s, left, top, width, items, size=20):
        y = top
        for it in items:
            lines = max(1, math.ceil(len(it) / ((width - 0.3) * 132 / size)))
            h = lines * size / 72 * 1.3 + 0.04
            dot = s.shapes.add_shape(MSO_SHAPE.OVAL, Emu(int((self.x(left, 0.12) if not self.rtl else W - left - 0.12) * EMU)), Emu(int((y + size / 72 * 0.45) * EMU)), Emu(int(0.1 * EMU)), Emu(int(0.1 * EMU)))
            dot.fill.solid()
            dot.fill.fore_color.rgb = rgb(self.accent)
            dot.line.fill.background()
            self.text(s, left + 0.3, y, width - 0.3, h, it, size, "E6E3F2", build=False)
            s._anims.append((dot.shape_id, "fade"))
            s._anims.append((s.shapes[-1].shape_id, "up"))
            y += h + 0.18
        return y

    def panel(self, s, left, top, width, height, build=True):
        r = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Emu(int(self.x(left, width) * EMU)), Emu(int(top * EMU)), Emu(int(width * EMU)), Emu(int(height * EMU)))
        r.adjustments[0] = 0.08
        r.fill.solid()
        r.fill.fore_color.rgb = rgb("221E44")
        sp = r.fill._xPr.find(qn("a:solidFill"))
        clr = sp[0]
        a = etree.SubElement(clr, qn("a:alpha"))
        a.set("val", "62000")
        r.line.color.rgb = rgb("8E88B3")
        r.line.width = Pt(0.75)
        ln = r.line._get_or_add_ln().find(qn("a:solidFill"))[0]
        etree.SubElement(ln, qn("a:alpha")).set("val", "45000")
        r.shadow.inherit = False
        if build:
            s._anims.append((r.shape_id, "zoom"))
        return r

    def picture(self, s, item, left, top, size, idx=0, build=True):
        hid = item.get("id") if isinstance(item, dict) else None
        path = item.get("image") if isinstance(item, dict) else None
        if hid and hid in self.heroes:
            path = self.heroes[hid]
        elif not path or not os.path.exists(path):
            colors = self.theme["orbs"]
            color = (item.get("color") if isinstance(item, dict) else None) or colors[idx % len(colors)]
            kind = (item.get("orb") if isinstance(item, dict) else None) or "planet"
            path = self.img(f"orb{self.n}_{idx}.png")
            orb(color.lstrip("#"), path, kind, self.seed + self.n * 10 + idx)
        if hid:
            self.heroes.setdefault(hid, path)
        pic = s.shapes.add_picture(path, Emu(int(self.x(left, size) * EMU)), Emu(int(top * EMU)), Emu(int(size * EMU)), Emu(int(size * EMU)))
        pic.name = f"!!{hid}" if hid else (item.get("name") if isinstance(item, dict) and item.get("name") else f"Visual {self.n}.{idx}")
        if build and not hid:
            s._anims.append((pic.shape_id, "zoom"))
        if isinstance(item, dict) and item.get("grow"):
            s._anims.append((pic.shape_id, "grow"))
        return pic

    def footer(self, s):
        if self.spec.get("slide_numbers", True):
            self.text(s, 0.55, H - 0.5, 1.0, 0.3, str(self.n), 10, "8E88B3", build=False)

    def title_slide(self, d):
        s = self.new_slide("title", d.get("notes"))
        self.picture(s, d.get("visual", {"orb": "sun", "color": self.theme["orbs"][0], "id": "sun"}), 8.2, 1.2, 4.6, 0, build=False)
        if d.get("eyebrow"):
            self.text(s, 0.8, 1.55, 6.6, 0.4, d["eyebrow"], 16, self.accent, True, name="KICKER")
        self.text(s, 0.8, 2.05, 6.8, 2.2, d.get("title", ""), 50, bold=True, spacing=1.0, name="TITLE")
        if d.get("subtitle"):
            self.text(s, 0.8, 4.2, 6.4, 0.9, d["subtitle"], 18, "C9C4DE")
        if d.get("presenter"):
            self.text(s, 0.8, 5.35, 6.4, 0.45, d["presenter"], 20, bold=True)
        if d.get("info"):
            self.text(s, 0.8, 5.8, 6.4, 0.4, d["info"], 13, self.accent)
        return s

    def section_slide(self, d):
        s = self.new_slide("section", d.get("notes"))
        if d.get("visual", True):
            v = d.get("visual") if isinstance(d.get("visual"), dict) else {"orb": "sun", "color": self.theme["orbs"][0], "id": "sun"}
            self.picture(s, v, 8.9, 2.1, 3.2, 1, build=False)
        if d.get("eyebrow"):
            self.text(s, 0.8, 2.55, 7.4, 0.45, d["eyebrow"], 17, self.accent, True, name="KICKER")
        self.text(s, 0.8, 3.05, 7.6, 1.6, d.get("title", ""), 54, bold=True, spacing=1.0, name="TITLE")
        self.footer(s)
        return s

    def bullets_slide(self, d):
        s = self.new_slide("bullets", d.get("notes"))
        self.text(s, 0.8, 0.6, 11.7, 0.9, d.get("title", ""), 36, bold=True, name="TITLE")
        has_vis = d.get("visual", True)
        width = 7.2 if has_vis else 11.5
        self.bullets(s, 0.8, 1.85, width, d.get("bullets", [])[:5])
        if has_vis:
            v = d.get("visual") if isinstance(d.get("visual"), dict) else {}
            self.picture(s, v, 9.0, 2.0, 3.4, 2)
        if d.get("footnote"):
            self.text(s, 0.8, H - 1.0, 11.0, 0.4, d["footnote"], 12, "A39DC4")
        self.footer(s)
        return s

    def cards_slide(self, d):
        s = self.new_slide("cards", d.get("notes"))
        self.text(s, 0.8, 0.6, 11.7, 0.9, d.get("title", ""), 36, bold=True, name="TITLE")
        cards = d.get("cards", [])[:4]
        n = max(1, len(cards))
        gap = 0.35
        cw = (11.7 - gap * (n - 1)) / n
        top, ch = 1.75, 3.9
        for i, c in enumerate(cards):
            left = 0.8 + i * (cw + gap)
            self.panel(s, left, top, cw, ch)
            sz = min(1.5, cw * 0.55)
            self.picture(s, c, left + (cw - sz) / 2, top + 0.3, sz, i)
            self.text(s, left + 0.25, top + 0.45 + sz, cw - 0.5, 0.5, c.get("title", ""), 18, self.accent, True)
            self.text(s, left + 0.25, top + 0.95 + sz, cw - 0.5, ch - sz - 1.1, c.get("text", ""), 13, "D9D6E8")
            if i < n - 1:
                self.text(s, left + cw + gap / 2 - 0.15, top + ch / 2 - 0.25, 0.3, 0.5, "‹" if self.rtl else "›", 24, "8E88B3", fx="wipe")
        if d.get("stat"):
            st = d["stat"]
            self.text(s, 0.8, 6.0, 11.7, 0.6, [f"{st.get('value', '')}  {st.get('label', '')}"], 20, "FFFFFF", True, align=PP_ALIGN.CENTER)
        self.footer(s)
        return s

    def flow_slide(self, d):
        s = self.new_slide("flow", d.get("notes"))
        self.text(s, 0.8, 0.6, 11.7, 0.9, d.get("title", ""), 36, bold=True, name="TITLE")
        steps = d.get("steps", [])[:5]
        n = max(1, len(steps))
        seg = 11.7 / n
        sz = min(1.7, seg * 0.62)
        for i, st in enumerate(steps):
            left = 0.8 + i * seg
            self.picture(s, st, left + (seg - sz) / 2, 1.9, sz, i)
            self.text(s, left + 0.1, 1.95 + sz, seg - 0.2, 0.45, st.get("title", ""), 17, self.accent, True, align=PP_ALIGN.CENTER)
            self.text(s, left + 0.1, 2.4 + sz, seg - 0.2, 1.0, st.get("text", ""), 12, "D9D6E8", align=PP_ALIGN.CENTER)
            if i < n - 1:
                self.text(s, left + seg - 0.2, 1.9 + sz / 2 - 0.25, 0.4, 0.5, "←" if self.rtl else "→", 22, self.accent, fx="wipe", align=PP_ALIGN.CENTER)
        if d.get("note"):
            self.panel(s, 2.3, 5.75, 8.7, 0.95)
            self.text(s, 2.6, 5.9, 8.1, 0.7, d["note"], 14, "E6E3F2", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        self.footer(s)
        return s

    def split_slide(self, d):
        s = self.new_slide("split", d.get("notes"))
        self.text(s, 0.8, 0.6, 11.7, 0.9, d.get("title", ""), 36, bold=True, name="TITLE")
        cols = d.get("columns", [])[:2]
        for i, c in enumerate(cols):
            left = 0.8 + i * 6.25
            vis = c.get("visuals", [{}])[:4]
            vs = 1.1
            for k, v in enumerate(vis):
                self.picture(s, v, left + k * (vs + 0.15), 1.9, vs, i * 4 + k)
            self.text(s, left, 3.3, 5.4, 0.5, c.get("title", ""), 20, self.accent, True)
            self.text(s, left, 3.85, 5.4, 2.0, c.get("text", ""), 14, "D9D6E8")
        line = s.shapes.add_connector(1, Emu(int(W / 2 * EMU)), Emu(int(1.7 * EMU)), Emu(int(W / 2 * EMU)), Emu(int(6.6 * EMU)))
        line.line.color.rgb = rgb("7FC8FF")
        line.line.width = Pt(1.5)
        line.line.dash_style = 7
        line.name = "Divider"
        s._anims.append((line.shape_id, "wipe"))
        if d.get("divider_label"):
            self.text(s, W / 2 - 1.5, 6.65, 3.0, 0.35, d["divider_label"], 11, "7FC8FF", align=PP_ALIGN.CENTER, build=False)
        self.footer(s)
        return s

    def closing_slide(self, d):
        s = self.new_slide("closing", d.get("notes"))
        self.picture(s, d.get("visual", {"orb": "sun", "color": self.theme["orbs"][0], "id": "sun"}), 0.6, 1.0, 4.2, 0, build=False)
        if d.get("eyebrow"):
            self.text(s, 5.6, 1.2, 7.0, 0.4, d["eyebrow"], 16, self.accent, True, name="KICKER")
        self.text(s, 5.6, 1.65, 7.0, 1.1, d.get("title", "Thank you"), 46, bold=True, name="TITLE")
        y = self.bullets(s, 5.6, 2.95, 7.0, d.get("bullets", [])[:4], 16)
        for cr in d.get("credits", [])[:3]:
            self.text(s, 5.6, max(y + 0.15, 5.4), 7.0, 0.35, cr, 13, self.accent, True)
            y = max(y + 0.15, 5.4) + 0.32
        return s

    def animate(self, s, idx):
        sld = s._element
        if idx > 0 and self.spec.get("morph", True):
            ac = etree.fromstring('<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" Requires="p159"><p:transition spd="slow" p14:dur="1400"><p159:morph option="byObject"/></p:transition></mc:Choice><mc:Fallback><p:transition spd="slow"><p:fade/></p:transition></mc:Fallback></mc:AlternateContent>')
        else:
            ac = etree.fromstring('<p:transition xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" spd="slow"><p:fade/></p:transition>')
        sld.append(ac)
        anims = s._anims if self.spec.get("animations", True) else []
        if not anims:
            return
        cid = [3]

        def nid():
            cid[0] += 1
            return cid[0]

        def vis(sp):
            return f'<p:set><p:cBhvr><p:cTn id="{nid()}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn><p:tgtEl><p:spTgt spid="{sp}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>'

        def fade(sp, dur, flt="fade"):
            return f'<p:animEffect transition="in" filter="{flt}"><p:cBhvr><p:cTn id="{nid()}" dur="{dur}"/><p:tgtEl><p:spTgt spid="{sp}"/></p:tgtEl></p:cBhvr></p:animEffect>'

        def move(sp, dur, attr, start):
            return f'<p:anim calcmode="lin" valueType="num"><p:cBhvr additive="base"><p:cTn id="{nid()}" dur="{dur}" decel="100000" fill="hold"/><p:tgtEl><p:spTgt spid="{sp}"/></p:tgtEl><p:attrNameLst><p:attrName>{attr}</p:attrName></p:attrNameLst></p:cBhvr><p:tavLst><p:tav tm="0"><p:val><p:strVal val="{start}"/></p:val></p:tav><p:tav tm="100000"><p:val><p:strVal val="#{attr}"/></p:val></p:tav></p:tavLst></p:anim>'

        step = 90 if len(anims) > 12 else 140
        pars = []
        t0 = 0
        for k, (sp, kind) in enumerate(anims):
            node = "afterEffect" if k == 0 else "withEffect"
            delay = 0 if k == 0 else t0
            if kind == "grow":
                pars.append(f'<p:par><p:cTn id="{nid()}" presetID="6" presetClass="emph" presetSubtype="0" fill="hold" grpId="1" nodeType="{node}"><p:stCondLst><p:cond delay="{delay + 900}"/></p:stCondLst><p:childTnLst><p:animScale><p:cBhvr><p:cTn id="{nid()}" dur="2600" accel="20000" decel="80000" fill="hold"/><p:tgtEl><p:spTgt spid="{sp}"/></p:tgtEl></p:cBhvr><p:by x="140000" y="140000"/></p:animScale></p:childTnLst></p:cTn></p:par>')
                continue
            head = lambda pid, sub: f'<p:par><p:cTn id="{nid()}" presetID="{pid}" presetClass="entr" presetSubtype="{sub}" fill="hold" grpId="0" nodeType="{node}"><p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst>'
            if kind == "zoom":
                body = head(53, 16) + vis(sp) + fade(sp, 700) + move(sp, 700, "ppt_w", "#ppt_w*0.9") + move(sp, 700, "ppt_h", "#ppt_h*0.9")
            elif kind == "fade":
                body = head(10, 0) + vis(sp) + fade(sp, 600)
            elif kind == "wipe":
                body = head(22, 1) + vis(sp) + fade(sp, 800, "wipe(up)")
            else:
                body = head(42, 0) + vis(sp) + fade(sp, 550) + move(sp, 550, "ppt_y", "#ppt_y+0.025")
            pars.append(body + '</p:childTnLst></p:cTn></p:par>')
            t0 = delay + step
        outer = nid()
        inner = nid()
        xml = (f'<p:timing xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst><p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
               f'<p:par><p:cTn id="{outer}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst><p:par><p:cTn id="{inner}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
               + "".join(pars) +
               '</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst><p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq></p:childTnLst></p:cTn></p:par></p:tnLst>'
               '</p:timing>')
        sld.append(etree.fromstring(xml))

    def build(self):
        kinds = {"title": self.title_slide, "section": self.section_slide, "bullets": self.bullets_slide, "cards": self.cards_slide, "flow": self.flow_slide, "split": self.split_slide, "closing": self.closing_slide}
        for i, d in enumerate(self.spec.get("slides", [])):
            fn = kinds.get(d.get("type", "bullets"), self.bullets_slide)
            s = fn(d)
            self.animate(s, i)
        self.prs.core_properties.title = self.spec.get("title", "")
        self.prs.core_properties.author = self.spec.get("author", "")
        raw = self.out + ".raw.pptx"
        self.prs.save(raw)
        stamp_pptx(raw, self.out, {"theme": self.spec.get("theme", "space"), "slides": len(self.spec.get("slides", []))})
        os.remove(raw)
        return self.out


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("usage: build_deck.py deck.json out.pptx")
        sys.exit(1)
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    print(Deck(spec, sys.argv[2]).build())
