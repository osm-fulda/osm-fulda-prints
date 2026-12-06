#!/usr/bin/env python3
"""Aushang für politisch Interessierte: „OpenStreetMap gehört DIR.“ (A5, gezeichnet auf A4).

  aushang-gelb.png, aushang-gelb-a4.pdf (Bogen, 2x A5)
  aushang-gelb-quer.png, aushang-gelb-quer-a4.pdf (A5 quer, z.B. fürs Autofenster)

Motiv der Zielgruppe: Mitbestimmung, Macht über Daten, Unabhängigkeit von Konzernen.
Nur Typografie auf Gelb; funktioniert auch als Schwarzweiß-Kopie.
"""
from common import INK, M, TW, druck, text, cap, fit, bottom, page, build, paragraph, qr_block, footer, size

YELLOW = "#ffd43b"
SUB = "#6b5a12"
SMALL = ["Google Maps gehört Google.", "Apple Maps gehört Apple."]
CTA = "Bestimm mit, was über deine Stadt drinsteht. Scan und leg los."
CTA_BODY = "Die App StreetComplete stellt dir kurze Fragen. Jede Antwort ist sofort für alle sichtbar."
# Feste Zeilenumbrüche nach Sinn. DHL: Sendungsverfolgung und Filialsuche auf dhl.de seit April 2024
# (laut Presseberichten, nicht offiziell angekündigt).
BODY = ["Wer die Daten macht, bestimmt, was man findet.",
        "OpenStreetMap steckt in Komoot, Wikipedia und bei DHL.",
        "Über zwei Millionen Freiwillige machen die Daten –",
        "und kein Konzern kann sie für sich allein behalten."]


def poster():
    out = []
    small = SMALL
    ss = fit(small + ["OpenStreetMap gehört"], 600, 17)
    y = M + 6 + cap(600, ss)
    for l in small:
        out.append(text(M, y, l, ss, 500, SUB))
        y += ss * 1.25
    y += 4
    out.append(text(M, y, "OpenStreetMap gehört", ss, 700, INK))
    big = 112
    y += 8 + cap(700, big)
    out.append(text(M - 3, y, "DIR.", big, 700, INK))
    y += 16
    # Motiv der Zielgruppe: Mitbestimmung, Macht über Daten, Unabhängigkeit von Konzernen.
    # Feste Zeilenumbrüche nach Sinn.
    for i, line in enumerate(BODY):
        y += (druck.cap_height(600 if i == 0 else 500, 7.4) if i == 0 else 7.4 * 1.32)
        out.append(text(M, y, line, 7.4, 600 if i == 0 else 500, INK))
        assert druck.text_width(line, 600, 7.4) <= TW, line
    bottom(out, INK, SUB, INK, CTA, CTA_BODY, url=druck.go("loslegen"), qs=44, s1=8.6, s2=5.2, w1=700)
    return page(YELLOW, out)


def poster_quer():
    """Querformat (A4 quer gezeichnet): links die Botschaft, rechts Aufforderung, QR-Code und Absender."""
    w, h = size(quer=True)
    out = []
    lw = 152                        # linke Spalte
    rx = M + lw + 14                # rechte Spalte
    rw = w - M - rx
    foot = h - M + 3                # unterste Grundlinie, wie im Hochformat

    # links: Google/Apple, „OpenStreetMap gehört DIR.“, Begründung (Zeilen wie im Hochformat)
    ss = fit(SMALL + ["OpenStreetMap gehört"], 600, 17, lw)
    y = M + 4 + cap(600, ss)
    for l in SMALL:
        out.append(text(M, y, l, ss, 500, SUB))
        y += ss * 1.25
    y += 4
    out.append(text(M, y, "OpenStreetMap gehört", ss, 700, INK))
    bs, lead = 7.4, 7.4 * 1.32
    body_h = 14 + cap(600, bs) + (len(BODY) - 1) * lead     # Abstand DIR -> Text plus Textblock
    big = min(fit(["DIR."], 700, 140, lw + 3), (foot - y - 8 - body_h) / cap(700, 1))
    y += 8 + cap(700, big)
    out.append(text(M - 3, y, "DIR.", big, 700, INK))
    y += 14
    for i, line in enumerate(BODY):
        y += cap(600, bs) if i == 0 else lead
        assert druck.text_width(line, 600, bs) <= lw, line
        out.append(text(M, y, line, bs, 600 if i == 0 else 500, INK))
    assert y <= foot + 0.01, ("linke Spalte zu lang", round(y, 1))

    # rechts: Aufforderung oben, QR-Code groß darunter, Absender unten
    cs = 10.5
    y = M + 4 + cap(700, cs)
    for i, line in enumerate(["Bestimm mit, was über", "deine Stadt drinsteht.", "Scan und leg los."]):
        assert druck.text_width(line, 700, cs) <= rw, line
        out.append(text(rx, y + i * cs * 1.15, line, cs, 700, INK))
    y += 2 * cs * 1.15
    y = paragraph(out, rx, y + 4.5, CTA_BODY, 5.6, rw, 500, SUB, 1.3)
    y = paragraph(out, rx, y + 3.5, "Einzige Regel: Nur eintragen, was es wirklich gibt.", 5.6, rw, 600, INK, 1.3)
    fs = 5.4
    name_y = foot - fs * 1.25
    ls = 6.2
    label_y = name_y - fs - 7
    box_bottom = label_y - cap(700, ls) - 3
    # QR-Code so groß wie der Platz zwischen Text und Adresse erlaubt (samt Ruhezone, 4 Module je Seite)
    n = round(1 / druck.qr_path(druck.go("loslegen"), 0, 0, 1)[3])
    qs = min((box_bottom - y - 8) / (1 + 8 / n), rw / (1 + 8 / n), 64)
    assert qs >= 40, ("QR-Code zu klein", round(qs, 1))
    pad = 4 * qs / n
    qy = box_bottom - pad - qs
    qr_block(out, rx + pad, qy, qs, druck.go("loslegen"))
    out.append(text(rx, label_y, druck.show("loslegen"), ls, 700, INK))
    footer(out, rx, foot, INK, INK, size=fs, two_lines=True, width=rw)
    return page(YELLOW, out, quer=True)


if __name__ == "__main__":
    druck.use_project_fonts()
    build("aushang-gelb", poster())
    build("aushang-gelb-quer", poster_quer(), quer=True)
