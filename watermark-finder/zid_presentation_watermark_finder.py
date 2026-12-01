import datetime
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
import zipfile

import numpy as np
from PIL import Image, ImageFilter

NS = "urn:zid-ai:presentation-skill"
GW, GH, BLOCK = 480, 270, 4
STRENGTH = 2.6
THRESHOLD = 8.0


def _pattern():
    seed = int.from_bytes(hashlib.sha256(b"Zid AI | Zid Presentation Skill | v1").digest()[:8], "big")
    return np.where(np.random.default_rng(seed).random((GH, GW)) < 0.5, -1.0, 1.0).astype(np.float32)


def mark_image(img):
    img = img.convert("RGB")
    w, h = img.size
    p = Image.fromarray(((_pattern() + 1) * 127.5).astype(np.uint8)).resize((w, h), Image.NEAREST)
    p = (np.asarray(p, np.float32) / 127.5 - 1)[..., None]
    a = np.asarray(img, np.float32) + STRENGTH * p
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def score_image(img):
    g = img.convert("L").resize((GW * BLOCK, GH * BLOCK), Image.BILINEAR)
    a = np.asarray(g, np.float32)
    hp = a - np.asarray(g.filter(ImageFilter.BoxBlur(5)), np.float32)
    b = hp.reshape(GH, BLOCK, GW, BLOCK).mean(axis=(1, 3))
    b = b - b.mean()
    sd = b.std()
    if sd < 1e-6:
        return 0.0
    return float((b * _pattern()).sum() / (sd * np.sqrt(b.size)))


def _slide_backgrounds(z):
    names = z.namelist()
    pres = z.read("ppt/presentation.xml").decode("utf8")
    m = re.search(r'<p:sldSz cx="(\d+)" cy="(\d+)"', pres)
    sw, sh = (int(m.group(1)), int(m.group(2))) if m else (12192000, 6858000)
    out = {}
    for n in names:
        mm = re.match(r"ppt/slides/(slide\d+)\.xml$", n)
        if not mm:
            continue
        x = z.read(n).decode("utf8")
        relp = f"ppt/slides/_rels/{mm.group(1)}.xml.rels"
        if relp not in names:
            continue
        rels = dict(re.findall(r'Id="(rId\d+)"[^>]*?Target="\.\./media/([^"]+)"', z.read(relp).decode("utf8")))
        rels.update(dict((b, a) for a, b in re.findall(r'Target="\.\./media/([^"]+)"[^>]*?Id="(rId\d+)"', z.read(relp).decode("utf8"))))
        for pic in re.findall(r"<p:pic>.*?</p:pic>", x, re.S):
            e = re.search(r'r:embed="(rId\d+)"', pic)
            ext = re.search(r'<a:ext cx="(\d+)" cy="(\d+)"', pic)
            if e and ext and int(ext.group(1)) >= sw * 0.9 and int(ext.group(2)) >= sh * 0.9 and e.group(1) in rels:
                out["ppt/media/" + rels[e.group(1)]] = mm.group(1)
    return out


def stamp_pptx(src, dst, info=None):
    info = info or {}
    tmp = dst + ".tmp"
    with zipfile.ZipFile(src) as z:
        bgs = _slide_backgrounds(z)
        names = z.namelist()
        n = 1
        while f"customXml/item{n}.xml" in names:
            n += 1
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as o:
            for item in z.infolist():
                data = z.read(item.filename)
                src_im = Image.open(io.BytesIO(data)) if item.filename in bgs and item.filename.lower().endswith((".jpg", ".jpeg", ".png")) else None
                if src_im is not None and src_im.mode in ("RGBA", "LA", "P") and src_im.convert("RGBA").getextrema()[3][0] < 255:
                    src_im = None
                if src_im is not None:
                    im = mark_image(src_im)
                    buf = io.BytesIO()
                    if item.filename.lower().endswith(".png"):
                        im.save(buf, "PNG")
                    else:
                        im.save(buf, "JPEG", quality=92)
                    data = buf.getvalue()
                elif item.filename == "[Content_Types].xml":
                    t = data.decode("utf8")
                    if 'Extension="xml"' not in t:
                        t = t.replace("<Default ", '<Default Extension="xml" ContentType="application/xml"/><Default ', 1)
                    t = t.replace("</Types>", f'<Override PartName="/customXml/itemProps{n}.xml" ContentType="application/vnd.openxmlformats-officedocument.customXmlProperties+xml"/></Types>')
                    data = t.encode("utf8")
                elif item.filename == "ppt/_rels/presentation.xml.rels":
                    t = data.decode("utf8")
                    ids = [int(i) for i in re.findall(r'Id="rId(\d+)"', t)]
                    rid = max(ids + [0]) + 1
                    t = t.replace("</Relationships>", f'<Relationship Id="rId{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/customXml" Target="../customXml/item{n}.xml"/></Relationships>')
                    data = t.encode("utf8")
                o.writestr(item, data)
            made = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            meta = {"by": "Zid Presentation Skill", "maker": "Zid (zid-ai.dev)", "made": made}
            meta.update({k: str(v) for k, v in info.items()})
            attrs = " ".join(f'{k}="{v}"' for k, v in meta.items())
            o.writestr(f"customXml/item{n}.xml", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><zid:stamp xmlns:zid="{NS}" v="1" {attrs}/>')
            o.writestr(f"customXml/itemProps{n}.xml", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><ds:datastoreItem ds:itemID="{{{str(uuid.uuid4()).upper()}}}" xmlns:ds="http://schemas.openxmlformats.org/officeDocument/2006/customXml"><ds:schemaRefs><ds:schemaRef ds:uri="{NS}"/></ds:schemaRefs></ds:datastoreItem>')
            o.writestr(f"customXml/_rels/item{n}.xml.rels", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/customXmlProps" Target="itemProps{n}.xml"/></Relationships>')
    shutil.move(tmp, dst)
    return dst


def check_pptx(path):
    found = {"signature": None, "slides": 0, "marked": 0, "best": 0.0}
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if n.startswith("customXml/item") and n.endswith(".xml") and "Props" not in n:
                t = z.read(n).decode("utf8", "ignore")
                if NS in t and "zid:stamp" in t:
                    found["signature"] = dict(re.findall(r'(\w+)="([^"]*)"', t.split("zid:stamp", 1)[1]))
        bgs = _slide_backgrounds(z)
        seen = set()
        for media, slide in bgs.items():
            if slide in seen:
                continue
            seen.add(slide)
            found["slides"] += 1
            try:
                s = score_image(Image.open(io.BytesIO(z.read(media))))
            except Exception:
                continue
            found["best"] = max(found["best"], s)
            if s >= THRESHOLD:
                found["marked"] += 1
    return found


def check_images(images):
    found = {"signature": None, "slides": 0, "marked": 0, "best": 0.0}
    for im in images:
        found["slides"] += 1
        s = score_image(im)
        found["best"] = max(found["best"], s)
        if s >= THRESHOLD:
            found["marked"] += 1
    return found


def check_pdf(path):
    d = tempfile.mkdtemp()
    if shutil.which("pdftoppm"):
        subprocess.run(["pdftoppm", "-r", "100", "-png", path, os.path.join(d, "p")], check=False, capture_output=True)
        files = sorted(f for f in os.listdir(d) if f.endswith(".png"))
        return check_images([Image.open(os.path.join(d, f)) for f in files])
    try:
        import fitz
        doc = fitz.open(path)
        ims = []
        for page in doc:
            pix = page.get_pixmap(dpi=100)
            ims.append(Image.open(io.BytesIO(pix.tobytes("png"))))
        return check_images(ims)
    except Exception:
        return None


def check(path):
    low = path.lower()
    if low.endswith(".pptx"):
        return check_pptx(path)
    if low.endswith(".pdf"):
        return check_pdf(path)
    return check_images([Image.open(path)])


def verdict(path, r):
    if r is None:
        return f"{os.path.basename(path)}: couldn't read this file."
    flat = not path.lower().endswith(".pptx")
    if r["signature"] and r["marked"]:
        head = "YES, made with the Zid Presentation Skill."
    elif flat and r["slides"] and r["marked"] * 2 >= r["slides"]:
        head = "YES, made with the Zid Presentation Skill (found in the hidden pattern; PDFs and pictures don't keep the signature)."
    elif r["marked"] or r["signature"]:
        head = "PROBABLY made with the Zid Presentation Skill (only part of the hidden mark was found, so it may have been edited)."
    else:
        head = "NO Zid watermark found."
    lines = [f"{os.path.basename(path)}: {head}", f"  hidden pattern: found on {r['marked']} of {r['slides']} slides (strength {r['best']:.0f}, needs {THRESHOLD:.0f})"]
    if r["signature"]:
        sig = r["signature"]
        lines.append(f"  hidden signature: {sig.get('by', '')}, by {sig.get('maker', '')}, made {sig.get('made', '')}")
    else:
        lines.append("  hidden signature: not found")
    return "\n".join(lines)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: zid_presentation_watermark_finder.py file.pptx [more files...]")
        print("       zid_presentation_watermark_finder.py --stamp in.pptx out.pptx")
        sys.exit(1)
    if sys.argv[1] == "--stamp":
        print(stamp_pptx(sys.argv[2], sys.argv[3]))
        sys.exit(0)
    for p in sys.argv[1:]:
        print(verdict(p, check(p)))
