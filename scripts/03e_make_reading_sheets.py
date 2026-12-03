"""Make printable reading sheets from docs/reading_scripts/SC*.tsv.

Writes docs/reading_scripts/sheets/<script>.html: right-to-left, numbered
lines, the mood of each block shown above it, and the reading instructions at
the top. Open a sheet in a browser on a phone or print it (A4).

Usage: python scripts/03e_make_reading_sheets.py
"""

import html
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("cut", ROOT / "scripts" / "03d_cut_read_script.py")
cut = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cut)

MOODS = {"neutral": "عادي وهادي", "happy": "مبسوط", "sad": "زعلان", "angry": "متضايق ومتعصب"}
INSTRUCTIONS = """
<ol>
<li>اقعد في أوضة هادية، من غير تليفزيون ولا مزيكا ولا مروحة عالية، وامسك الموبايل على بعد شبر من بقك.</li>
<li>سجل السكريبت كله في ملف واحد، من أول سطر لآخر سطر، بالترتيب.</li>
<li>اقرا بصوتك ولهجتك العادية، ونطق الكلمات الإنجليزي زي ما بتنطقها عادي.</li>
<li><b>بعد كل سطر اسكت حوالي تانيتين</b> قبل السطر اللي بعده. ده أهم حاجة، لأن البرنامج بيقطع التسجيل عند السكتات دي.</li>
<li>الإحساس المكتوب فوق كل جزء (مبسوط، زعلان، متضايق، عادي) اقراه بيه بشكل طبيعي، من غير تمثيل مبالغ فيه.</li>
<li>لو غلطت في سطر أو نسيت كلمة: <b>ماتعيدش السطر</b>. كمل عادي، واكتب رقم السطر على الورقة أو ابعته لنا.</li>
<li>لو تعبت، دوس pause في برنامج التسجيل واستريح، وبعدين كمل في نفس الملف.</li>
</ol>
<p class="en">Read every line in order in one recording, in your normal Egyptian accent. Pause about two seconds after each line.
If you make a mistake, do not repeat the line: carry on and note its number. Readers must not be any of the 24 diary corpus speakers,
and sign the consent form before recording.</p>
"""
CSS = """
body { font-family: "Segoe UI", Tahoma, Arial, sans-serif; max-width: 46rem; margin: 2rem auto; padding: 0 1rem;
       line-height: 1.9; color: #111; }
h1 { font-size: 1.4rem; } h2 { font-size: 1.05rem; margin: 1.6rem 0 .4rem; color: #444; }
ol.lines { padding-inline-start: 2.6rem; } ol.lines li { margin: .35rem 0; font-size: 1.2rem; }
.en { direction: ltr; text-align: left; color: #555; font-size: .9rem; }
.box { border: 1px solid #bbb; border-radius: 6px; padding: .5rem 1rem; margin-bottom: 1.5rem; }
@media print { body { margin: 0; } .box { break-after: page; } }
"""


def sheet(path):
    title = next(r[1:].strip() for r in path.read_text(encoding="utf-8").splitlines() if r.startswith("#"))
    lines = cut.read_script(path.stem)
    parts, mood, number = [], None, 0
    for style, text in lines:
        number += 1
        if style != mood:
            if mood is not None:
                parts.append("</ol>")
            parts.append(f'<h2>الإحساس: {MOODS[style]}</h2><ol class="lines" start="{number}">')
            mood = style
        parts.append(f"<li>{html.escape(text)}</li>")
    parts.append("</ol>")
    return (f'<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f"<title>{path.stem}</title><style>{CSS}</style></head><body>"
            f"<h1>{path.stem}: {html.escape(title.split(':', 1)[1].strip())}</h1>"
            f'<div class="box"><b>إزاي تقرا</b>{INSTRUCTIONS}</div>{"".join(parts)}</body></html>')


if __name__ == "__main__":
    out = cut.SCRIPTS_DIR / "sheets"
    out.mkdir(exist_ok=True)
    for path in sorted(cut.SCRIPTS_DIR.glob("SC*.tsv")):
        (out / f"{path.stem}.html").write_text(sheet(path), encoding="utf-8")
    print(f"Wrote {len(list(out.glob('*.html')))} sheets to {out}")
