#!/usr/bin/env python3
"""OSM-Fulda-Aushang, der klassische – für Pinnwand, Schwarzes Brett und Schaufenster.

Ein QR-Code zum Einstieg (StreetComplete), die Community dezent in der Fußzeile.
Gestaltet auf A5 (148 x 210), gedruckt auf 134 x 190 mm wie die anderen Aushänge
(../gemeinsam/make_a4.py: a5_two_up, zwei pro A4-Bogen, je mittig auf einer A5-Hälfte).

Nur eine Seite. Pinnwand/Brett: einseitig drucken (Seite 1). Glasscheibe: beidseitig, dann ist
die Vorderseite von innen und außen lesbar.
  aushang-klassisch-a4.pdf       – Seite 1 mit Schnittlinie in der Mitte, Seite 2 = dieselbe Seite ohne Linien für Duplex
  aushang-klassisch.svg/png      – Einzelseite zur Kontrolle
  aushang-klassisch-quer-a4.pdf  – A5 quer (z.B. fürs Autofenster), zwei übereinander auf A4 hoch
  aushang-klassisch-quer.svg/png – Einzelseite quer zur Kontrolle

Schrift, Titelbild und URLs aus ../gemeinsam (druck.py).
"""
import base64
import os
import sys
import tempfile
import subprocess
from xml.sax.saxutils import escape

import qrcode
from fontTools.ttLib import TTFont
from qrcode.constants import ERROR_CORRECT_M

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gemeinsam"))
import druck  # noqa: E402
import make_a4  # noqa: E402

FONT_DIR = druck.FONT_DIR
# Titelbild eingebettet: librsvg lädt keine Dateien außerhalb des SVG-Ordners.
# Ohne Titelbild (community.toml) steht oben stattdessen Logo und Schriftzug.
def _banner(path):
    """Titelbild als data-URI. PNG und JPEG direkt, SVG über rsvg-convert, alles andere über Pillow als PNG."""
    ext = os.path.splitext(path)[1].lower()
    if ext in (".png", ".jpg", ".jpeg"):
        mime = "image/png" if ext == ".png" else "image/jpeg"
        with open(path, "rb") as f:
            data = f.read()
    elif ext == ".svg":
        mime = "image/png"
        data = subprocess.run(["rsvg-convert", "-w", "2048", path], check=True, capture_output=True).stdout
    else:
        from io import BytesIO
        from PIL import Image
        mime, buf = "image/png", BytesIO()
        Image.open(path).convert("RGB").save(buf, "PNG")
        data = buf.getvalue()
    return f"data:{mime};base64," + base64.b64encode(data).decode()


BANNER = _banner(druck.BANNER) if druck.BANNER else None
BANNER_RATIO = 2048 / 1280     # 16:10, andere Formate werden mittig beschnitten

W, H = 148, 210        # A5 in mm
M = 9                  # Rand (größer als nicht bedruckbarer Druckerrand)
TW = W - 2 * M         # Textbreite
INK = "#2d3335"
GREY = "#666"
ACCENT = "#3f7d32"     # Grün passend zur Karte im Banner


FRONT = {
    "headline": ["Du nutzt diese Karte jeden Tag.", "Ohne es zu wissen."],   # Zeilen
    "sub": f"Gemacht von Menschen wie dir – auch in {druck.ORT}.",
    "body": "OpenStreetMap ist die freie Datenbank hinter vielen Karten, Apps und Websites – vom "
            "Fahrradnavi bis zur Wander-App. Jeder Weg, jede Parkbank und jeder Spielplatz darin "
            "wurde von Freiwilligen eingetragen.",
    # Ein QR-Code, und zwar zum Einstieg: StreetComplete (wie die Aushänge in ../aushang-schule).
    # Die Community steht dezent in der Fußzeile, als Text.
    "cta": ["Fehlt was? Trag es ein."],                 # feste Zeilen
    "cta_body": "Die App StreetComplete stellt dir unterwegs kurze Fragen. Ein Fingertipp genügt.",
    "rule": "Einzige Regel: Nur eintragen, was es wirklich gibt.",
    # Absender: Name dunkel, Adressen grün – so groß und auffällig wie bei den anderen Aushängen
    "footer": (druck.ABSENDER, druck.KONTAKT),
}

# --- Schrift -----------------------------------------------------------------

WEIGHT_FILES = {700: "Bold", 600: "SemiBold", 500: "Medium", 400: "Regular"}
_fonts = {}


def font(weight):
    if weight not in _fonts:
        _fonts[weight] = TTFont(os.path.join(FONT_DIR, f"BarlowCondensed-{WEIGHT_FILES[weight]}.ttf"))
    return _fonts[weight]


def text_width(text, weight, size):
    f = font(weight)
    cmap, hmtx, upem = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    return sum(hmtx[cmap[ord(ch)]][0] for ch in text) / upem * size


def cap(weight, size):
    f = font(weight)
    return f["OS/2"].sCapHeight / f["head"].unitsPerEm * size


def wrap(text, weight, size, width):
    lines, cur = [], ""
    for word in text.split(" "):   # nur normale Leerzeichen – \u00a0 hält zusammen
        if not word:
            continue
        trial = f"{cur} {word}".strip()
        if cur and text_width(trial, weight, size) > width:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + [cur] if cur else lines


def text(x, y, s, size, weight=400, fill=INK, anchor="start"):
    return (f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}">{escape(s)}</text>')


def paragraph(out, x, y, s, size, width, weight=400, fill=INK, lead=1.3):
    """Fließtext; y = Oberkante. Gibt Unterkante (letzte Grundlinie) zurück."""
    base = y + cap(weight, size)
    for i, line in enumerate(wrap(s, weight, size, width)):
        out.append(text(x, base + i * size * lead, line, size, weight, fill))
    return base + i * size * lead


# --- QR ----------------------------------------------------------------------

def qr(out, url, x0, y0, size):
    q = qrcode.QRCode(error_correction=ERROR_CORRECT_M, border=0)
    q.add_data(url)
    q.make(fit=True)
    m = q.get_matrix()
    n = len(m)
    s = size / n
    parts = []
    for r, row in enumerate(m):
        c = 0
        while c < n:
            if row[c]:
                start = c
                while c < n and row[c]:
                    c += 1
                parts.append(f"M{x0 + start * s:.4f},{y0 + r * s:.4f}h{(c - start) * s:.4f}v{s:.4f}h{-(c - start) * s:.4f}z")
            else:
                c += 1
    out.append(f'<path d="{"".join(parts)}" fill="#000"/>')
    print(f"  {url[:45]:45} {size:.0f} mm, {s:.2f} mm/Modul")


# --- Seiten ------------------------------------------------------------------

HEAD_MAX, HEAD_LEAD = 11.0, 1.1


def headline_size():
    """Größte Schrift bis HEAD_MAX, bei der jede Zeile der Überschrift in die Breite passt."""
    return min(HEAD_MAX, *(HEAD_MAX * TW / text_width(l, 700, HEAD_MAX) for l in FRONT["headline"]))


def qr_cta(out, y_bottom):
    """StreetComplete-QR links, Aufforderung rechts daneben; Unterkante des QR-Codes bei y_bottom.

    Ruhezone 4 Module (ISO/IEC 18004): Der Grund ist weiß, links reicht der Seitenrand M dafür,
    darum steht der Code bündig an der Satzkante. Gibt die Oberkante der Ruhezone zurück.
    """
    qs = 36
    module = druck.qr_path(druck.go("loslegen"), 0, 0, qs)[3]
    pad = 4 * module
    assert M >= pad, "Seitenrand kleiner als die Ruhezone"
    qx, qy = M, y_bottom - qs
    qr(out, druck.go("loslegen"), qx, qy, qs)
    tx = qx + qs + pad + 2
    tw = W - M - tx
    s1, s2 = 7.0, 4.3
    y = qy + cap(700, s1)
    for i, line in enumerate(FRONT["cta"]):
        assert text_width(line, 700, s1) <= tw, line
        out.append(text(tx, y + i * s1 * 1.15, line, s1, 700))
    y += (len(FRONT["cta"]) - 1) * s1 * 1.15
    y = paragraph(out, tx, y + 3, FRONT["cta_body"], s2, tw)
    y = paragraph(out, tx, y + 2.2, FRONT["rule"], s2, tw, 600)
    out.append(text(tx, qy + qs, druck.show("loslegen"), 5.4, 700, ACCENT))
    assert y < qy + qs - 5.4 - 2, ("Text am QR-Code zu lang", round(y, 1))
    return qy - pad


def logo_head(out, bh, x=M, width=TW):
    """Ersatz fürs Titelbild: Logo und Schriftzug mittig, gleich hoch wie das Titelbild."""
    ks, sp = 5.0, 1.0
    ks = druck.shrink(druck.SCHRIFTZUG, 500, ks, width - len(druck.SCHRIFTZUG) * sp, "Schriftzug")
    ls = bh - 6 - cap(500, ks) - 4
    cx = x + width / 2
    out.append(druck.logo_svg(cx - ls / 2, M + 2, ls))
    out.append(text(cx + sp / 2, M + 2 + ls + 4 + cap(500, ks), druck.SCHRIFTZUG, ks, 500, GREY, "middle")
               .replace("<text ", f'<text letter-spacing="{sp}" ', 1))


def front(uid):
    out = []
    bh = TW / BANNER_RATIO
    if BANNER:
        out.append(f'<clipPath id="{uid}-banner"><rect x="{M}" y="{M}" width="{TW}" height="{bh:.2f}" rx="3"/></clipPath>')
        out.append(f'<image href="{BANNER}" x="{M}" y="{M}" width="{TW}" height="{bh:.2f}" '
                   f'preserveAspectRatio="xMidYMid slice" clip-path="url(#{uid}-banner)"/>')
    else:
        logo_head(out, bh)
    y = M + bh + 7
    hs = headline_size()
    y += cap(700, hs)
    for i, line in enumerate(FRONT["headline"]):
        out.append(text(M, y + i * hs * HEAD_LEAD, line, hs, 700))
    y += (len(FRONT["headline"]) - 1) * hs * HEAD_LEAD
    ss = druck.shrink(FRONT["sub"], 500, 6.2, TW, "Untertitel")
    y += 4.5 + cap(500, ss)
    out.append(text(M, y, FRONT["sub"], ss, 500, ACCENT))
    y = paragraph(out, M, y + 4.5, FRONT["body"], 4.3, TW)

    foot = H - M
    name, links = FRONT["footer"]
    fs = druck.shrink(f"{name} · {links}", 700, 3.9, TW, "Absenderzeile")   # gedruckt (134/148) gut 3,5 mm
    out.append(f'<text x="{M}" y="{foot:.2f}" font-size="{fs:.3f}" font-weight="700" fill="{INK}">'
               f'{escape(name)} · <tspan fill="{ACCENT}">{escape(links)}</tspan></text>')
    top = qr_cta(out, foot - 8)
    assert top >= y + 6, ("Vorderseite zu voll", round(y, 1), round(top, 1))
    return out


QW, QH = H, W          # A5 quer
QLW = 120              # linke Spalte quer: Titelbild, Überschrift, Text
QRX = M + QLW + 9      # rechte Spalte quer: Aufforderung, QR-Code, Absender
QRW = QW - M - QRX


def front_quer(uid):
    """A5 quer: links Titelbild, Überschrift und Text, rechts Aufforderung, großer QR-Code und Absender."""
    out = []
    bh = QLW / BANNER_RATIO
    if BANNER:
        out.append(f'<clipPath id="{uid}-banner"><rect x="{M}" y="{M}" width="{QLW}" height="{bh:.2f}" rx="3"/></clipPath>')
        out.append(f'<image href="{BANNER}" x="{M}" y="{M}" width="{QLW}" height="{bh:.2f}" '
                   f'preserveAspectRatio="xMidYMid slice" clip-path="url(#{uid}-banner)"/>')
    else:
        logo_head(out, bh, M, QLW)
    foot = QH - M
    y = M + bh + 6
    hs = min(HEAD_MAX, *(HEAD_MAX * QLW / text_width(l, 700, HEAD_MAX) for l in FRONT["headline"]))
    y += cap(700, hs)
    for i, line in enumerate(FRONT["headline"]):
        out.append(text(M, y + i * hs * HEAD_LEAD, line, hs, 700))
    y += (len(FRONT["headline"]) - 1) * hs * HEAD_LEAD
    ss = druck.shrink(FRONT["sub"], 500, 6.2, QLW, "Untertitel")
    y += 4 + cap(500, ss)
    out.append(text(M, y, FRONT["sub"], ss, 500, ACCENT))
    y = paragraph(out, M, y + 4, FRONT["body"], 4.3, QLW)
    assert y <= foot + 0.01, ("linke Spalte zu lang", round(y, 1), foot)

    # rechts: Aufforderung, QR-Code so groß wie Platz ist, Adresse, Absender in zwei Zeilen
    cs = 9.0
    lines = ["Fehlt was?", "Trag es ein."]
    y = M + cap(700, cs)
    for i, line in enumerate(lines):
        assert text_width(line, 700, cs) <= QRW, line
        out.append(text(QRX, y + i * cs * 1.15, line, cs, 700))
    y += (len(lines) - 1) * cs * 1.15
    # feste Zeilen nach Sinn (in der schmalen Spalte bricht der automatische Umbruch ungünstig)
    for lines, weight, gap in ((["Die App StreetComplete stellt dir", "unterwegs kurze Fragen.", "Ein Fingertipp genügt."], 400, 3),
                               (["Einzige Regel: Nur eintragen,", "was es wirklich gibt."], 600, 2.2)):
        y += gap + cap(weight, 4.8)
        for i, line in enumerate(lines):
            assert text_width(line, weight, 4.8) <= QRW, line
            out.append(text(QRX, y + i * 4.8 * 1.3, line, 4.8, weight))
        y += (len(lines) - 1) * 4.8 * 1.3
    name, links = FRONT["footer"]
    fs = min(druck.shrink(name, 700, 3.9, QRW, "Absender"), druck.shrink(links, 700, 3.9, QRW, "Kontakt"))
    out.append(text(QRX, foot - fs * 1.25, name, fs, 700))
    out.append(text(QRX, foot, links, fs, 700, ACCENT))
    ls = 5.4
    label_y = foot - fs * 1.25 - fs - 5
    out.append(text(QRX, label_y, druck.show("loslegen"), ls, 700, ACCENT))
    qbottom = label_y - cap(700, ls) - 3
    n = round(1 / druck.qr_path(druck.go("loslegen"), 0, 0, 1)[3])
    qs = min(qbottom - (y + 6), QRW)
    assert qs >= 36, ("QR-Code zu klein", round(qs, 1))
    assert 9 >= 4 * qs / n, "Abstand zur linken Spalte kleiner als die Ruhezone"   # weißer Grund, Ruhezone links im Spaltenabstand
    qr(out, druck.go("loslegen"), QRX, qbottom - qs, qs)
    return out


def a5(body, quer=False):
    w, h = (QW, QH) if quer else (W, H)
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}">',
        f'<rect width="{w}" height="{h}" fill="#fff"/>',
        f'<g font-family="Barlow Condensed">',
        *body,
        "</g></svg>",
    ])


use_project_fonts = druck.use_project_fonts


def render(svg_files, out):
    """PDF rendern und mit Ghostscript komprimieren (Titelbild sonst je Kopie verlustfrei)."""
    with tempfile.TemporaryDirectory() as tmp:
        raw = os.path.join(tmp, "roh.pdf")
        subprocess.run(["rsvg-convert", "-f", "pdf", "-o", raw, *svg_files], check=True)
        make_a4.compress(raw, out)


def main():
    os.chdir(druck.ausgabe("aushang"))
    use_project_fonts()
    print("Vorderseite:")
    with open("aushang-klassisch.svg", "w") as f:
        f.write(a5(front("v")))
    subprocess.run(["rsvg-convert", "-d", "300", "-p", "300", "-o", "aushang-klassisch.png", "aushang-klassisch.svg"],
                   check=True)
    with open("bogen-klassisch.svg", "w") as f:
        f.write(make_a4.a5_two_up(front, guides=True))
    with open("bogen-klassisch-ohne-linie.svg", "w") as f:
        f.write(make_a4.a5_two_up(front))
    render(["bogen-klassisch.svg", "bogen-klassisch-ohne-linie.svg"], "aushang-klassisch-a4.pdf")
    print("aushang-klassisch-a4.pdf geschrieben")
    print("Querformat:")
    with open("aushang-klassisch-quer.svg", "w") as f:
        f.write(a5(front_quer("q"), quer=True))
    subprocess.run(["rsvg-convert", "-d", "300", "-p", "300", "-o", "aushang-klassisch-quer.png",
                    "aushang-klassisch-quer.svg"], check=True)
    with open("bogen-klassisch-quer.svg", "w") as f:
        f.write(make_a4.a5_two_up(front_quer, guides=True, view=(QW, QH), quer=True))
    render(["bogen-klassisch-quer.svg"], "aushang-klassisch-quer-a4.pdf")
    print("aushang-klassisch-quer-a4.pdf geschrieben")


if __name__ == "__main__":
    main()
