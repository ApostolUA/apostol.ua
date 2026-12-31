"""Стрічка книжок крамниці під анонсами: обкладинки повільно пливуть, кожна — посилання.

Дані: data/shop/books.json, обкладинки: img/books/<slug>.png. Використовує build.py.
Рух зупиняється під курсором, кнопкою «Пауза» і коли в людини ввімкнено «зменшити рух».
"""
import html
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
e = lambda s: html.escape(str(s), quote=True)

CSS = """
.strip{margin-top:2.5rem;padding:1.2rem 0 .4rem;display:grid;gap:.9rem;border-radius:16px;overflow:hidden;color:#eef0fb;
background:radial-gradient(60% 90% at 78% 60%,rgba(227,196,124,.28),transparent 70%),linear-gradient(135deg,#23306b,#161d47)}
.strip .head{display:flex;align-items:center;justify-content:space-between;gap:.8rem 1rem;padding:0 1.3rem;flex-wrap:wrap}
.strip .eyebrow{font-family:var(--f-ui);font-size:.75rem;letter-spacing:.14em;text-transform:uppercase;font-weight:600;color:#e3c47c}
.strip b{display:block;font-family:var(--f-body);font-size:1.3rem;line-height:1.2}
.strip .acts{display:flex;gap:.6rem;align-items:center}
.strip .cta,.strip .pause{font-family:var(--f-ui);min-height:44px;border-radius:999px;display:inline-flex;align-items:center}
.strip .cta{font-weight:600;font-size:.95rem;padding:.5rem 1rem;background:#e3c47c;color:#1d1a2b;text-decoration:none}
.strip .pause{font-size:.85rem;min-width:44px;padding:.4rem .8rem;border:1px solid rgba(227,196,124,.6);background:rgba(18,17,28,.55);color:#eef0fb;cursor:pointer}
.strip a:focus-visible,.strip .pause:focus-visible{outline:3px solid #fff;outline-offset:3px}
.strip .run{overflow:hidden;-webkit-mask:linear-gradient(90deg,transparent,#000 8%,#000 92%,transparent);mask:linear-gradient(90deg,transparent,#000 8%,#000 92%,transparent)}
.strip .track{display:flex;gap:2rem;width:max-content;padding:.5rem 1rem 2.6rem;animation:strip-run 42s linear infinite}
.strip .track a{display:block;border-radius:6px;transition:transform .25s cubic-bezier(.22,1,.36,1)}
.strip .track a:hover{transform:translateY(-6px) rotate(2deg)}
.strip .track img{display:block;height:10rem;width:auto;filter:drop-shadow(0 14px 16px rgba(0,0,0,.5))}
.strip:hover .track,.strip:focus-within .track,.strip.paused .track{animation-play-state:paused}
@keyframes strip-run{to{transform:translateX(-50%)}}
@media (prefers-reduced-motion:reduce){.strip .track{animation:none}.strip .track a{transition:none}.strip .pause{display:none}
.strip .run{overflow-x:auto;-webkit-mask:none;mask:none}.strip .track a[aria-hidden]{display:none}}
"""

JS = """<script>
document.querySelectorAll('.strip .pause').forEach(function(b){b.addEventListener('click',function(){
var on=b.closest('.strip').classList.toggle('paused');b.setAttribute('aria-pressed',on);b.textContent=on?'Далі':'Пауза';});});
</script>"""


def strip_html():
    d = json.loads((ROOT / "data" / "shop" / "books.json").read_text(encoding="utf-8"))

    def run(copy):
        out = []
        for b in d["books"]:
            f = ROOT / "img" / "books" / (b["slug"] + ".png")
            src = f'/img/books/{e(b["slug"])}.png?v={int(f.stat().st_mtime)}'
            alt = "" if copy else f'Обкладинка книжки «{e(b["title"])}»'
            extra = ' aria-hidden="true" tabindex="-1"' if copy else ""
            out.append(f'<a href="{e(b["url"])}" target="_blank" rel="noopener"{extra}><img src="{src}" width="{b["w"]}" height="{b["h"]}" alt="{alt}" loading="lazy"></a>')
        return "".join(out)

    return ('<aside class="strip" aria-label="Книжки крамниці «Апостол»"><div class="head">'
            '<span><span class="eyebrow">Крамниця «Апостол»</span><b>Книжки, що плекають віру</b></span>'
            '<span class="acts"><button class="pause" type="button" aria-pressed="false">Пауза</button>'
            f'<a class="cta" href="{e(d["shop"])}" target="_blank" rel="noopener">Усі книжки →</a></span></div>'
            f'<div class="run"><div class="track">{run(False)}{run(True)}</div></div></aside>')
