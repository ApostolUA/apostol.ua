#!/usr/bin/env python3
"""Генерує сторінку «Про фонд»: /pro-fond/ (українською) і /about/ (англійською).

Запуск з кореня репозиторію:  python3 tools/build_about.py
Вигляд повторює головну apostol.ua (index.html): ті самі кольори, шрифт Manrope, верхня смуга з логотипом,
світла й темна тема. Стилі сторінки нижче, у CSS; знак © береться з tools/build.py.
Текст — нижче, у PAGES. Джерела фактів: ЄДР, статут 2016 року, shop.apostol.ua/o-nas/,
YouTube-канал «Місія „Апостол“». Чернетка з поясненнями: ../Сайт/Про фонд.md
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build import COPY, ROOT, write  # noqa: E402

SITE = "https://apostol.ua"
EMAIL = "ivan@apostol.ua"

CSS = """
:root{--bg:#faf7f0;--card:#fff;--card-2:#f2ede2;--line:#e8e1d2;--fg:#131517;--muted:#75706a;--blue:#0057b7;--on-blue:#fff;
--flag-blue:#0057b7;--flag-yellow:#ffd500;--font:"Manrope","Noto Sans",Arial,sans-serif;color-scheme:light;
padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#1f1f1f;--card:#2a2a2a;--card-2:#333;--line:#3d3d3d;
--fg:#f2f2f2;--muted:#a8a8a8;--blue:#4d8dff;--flag-blue:#2f86ff;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#1f1f1f;--card:#2a2a2a;--card-2:#333;--line:#3d3d3d;
--fg:#f2f2f2;--muted:#a8a8a8;--blue:#4d8dff;--flag-blue:#2f86ff;color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 var(--font)}
a{color:var(--blue)}button{font:inherit;color:inherit}h1,h2,p,ul,dl,dd{margin:0}
:focus-visible{outline:2px solid var(--blue);outline-offset:2px}
.wrap{max-width:1140px;margin:0 auto;padding-inline:max(16px,env(safe-area-inset-left,0px)) max(16px,env(safe-area-inset-right,0px))}
.skip{position:absolute;left:-999px;top:0;background:var(--blue);color:var(--on-blue);padding:8px 14px;border-radius:0 0 8px 0;font-weight:700;z-index:2}
.skip:focus{left:0}
/* верхня смуга: як на головній */
.bar .wrap{display:flex;align-items:center;gap:14px;padding-block:14px}
.logo{font-weight:800;font-size:30px;line-height:1;letter-spacing:-.01em;text-decoration:none;color:var(--flag-blue);white-space:nowrap}
.logo .u{color:var(--flag-yellow)}
.here{font-weight:700;font-size:17px;color:var(--fg);padding-left:14px;border-left:1px solid var(--line);white-space:nowrap}
.bar nav{margin-left:auto;display:flex;align-items:center;gap:8px}
.theme{width:38px;height:38px;border:1px solid var(--line);border-radius:8px;background:var(--card);display:grid;place-items:center;cursor:pointer;padding:0}
.theme:hover{border-color:var(--muted)}
.theme .sun,.dark .theme .moon{display:none}.dark .theme .sun{display:block}
.btn{white-space:nowrap;border-radius:8px;padding:8px 16px;font-weight:700;font-size:14px;text-decoration:none;background:var(--card-2);color:var(--fg)}
.btn:hover{filter:brightness(.97)}
.btn.on{background:var(--blue);color:var(--on-blue)}
@media (max-width:560px){.logo{font-size:22px}.here{font-size:15px;padding-left:10px}.bar .wrap{gap:10px}.bar nav{gap:6px}.theme{width:34px;height:34px}.bar .btn{padding-inline:10px}}
@media (max-width:360px){.logo{font-size:19px}.here{display:none}}
/* заголовок сторінки */
.head{padding-block:28px 8px}
.head h1{font-weight:800;font-size:clamp(30px,6vw,44px);line-height:1.15;letter-spacing:-.02em}
.head p{color:var(--muted);font-size:clamp(16px,2.4vw,19px);margin-top:10px;max-width:40rem}
.langs{display:flex;gap:8px;margin-top:18px}
/* ліворуч зміст, праворуч текст: як фільтри й стрічка на головній */
.main{display:grid;gap:24px;padding-block:24px 56px}
.toc{display:none}
@media (min-width:900px){.main{grid-template-columns:250px minmax(0,1fr);gap:40px}
.toc{display:flex;flex-direction:column;gap:2px;position:sticky;top:20px;align-self:start}
.toc b{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);font-weight:700;margin-bottom:8px}
.toc a{color:var(--fg);text-decoration:none;font-weight:600;font-size:15px;padding:6px 0}
.toc a:hover{color:var(--blue)}}
.prose{display:grid;gap:16px}
.prose section{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:clamp(18px,3.5vw,28px);display:grid;gap:14px;scroll-margin-top:16px}
.prose h2{font-weight:800;font-size:clamp(20px,3.4vw,24px);line-height:1.25;letter-spacing:-.01em}
.prose p,.prose li{max-width:44rem}
.prose ul{padding-left:1.2rem;display:grid;gap:8px}
.prose li::marker{color:var(--blue)}
.prose a{font-weight:600;text-underline-offset:.15em}
.facts{display:grid}
.facts div{display:grid;gap:2px;padding-block:12px;border-top:1px solid var(--line)}
.facts div:first-child{border-top:0;padding-top:0}.facts div:last-child{padding-bottom:0}
.facts dt{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);font-weight:700}
.facts dd{font-weight:600}
@media (min-width:36rem){.facts div{grid-template-columns:13rem 1fr;gap:16px;align-items:baseline}}
footer{border-top:1px solid var(--line);color:var(--muted);font-size:14px}
footer .wrap{display:flex;flex-wrap:wrap;gap:8px 28px;justify-content:space-between;padding-block:24px 40px}
footer a{color:inherit}
.visually-hidden{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.copy{width:1em;height:1em;vertical-align:-.12em;fill:none;stroke:currentColor;stroke-width:1.6}
"""

# кнопка теми: та сама, що на головній (місяць у світлій темі, сонце в темній)
THEME_BTN = ('<button class="theme" id="theme" type="button" aria-label="{label}" title="{label}">'
             '<svg class="moon" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
             'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>'
             '<svg class="sun" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
             'stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 '
             '17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg></button>')
# клас .dark на <html> каже кнопці, яку іконку показати; сам вигляд теми задає CSS
THEME_JS = """<script>(function(){var r=document.documentElement,m=matchMedia('(prefers-color-scheme:dark)');
function dark(){return r.dataset.theme?r.dataset.theme==='dark':m.matches}
function mark(){r.classList.toggle('dark',dark())}
mark();m.addEventListener('change',mark);
document.getElementById('theme').addEventListener('click',function(){r.dataset.theme=dark()?'light':'dark';mark()})})()</script>"""


PAGES = {
    "uk": {
        "path": "pro-fond",
        "title": "Про фонд «Апостол» · apostol.ua",
        "desc": "Благодійний фонд «Апостол» з Івано-Франківська: що ми робимо, реквізити й контакт.",
        "toc": "На сторінці",
        "theme": "Світла / темна тема",
        "shop": "Магазин",
        "home": "apostol.ua, на головну",
        "crumb": "Про фонд",
        "h1": "Про фонд",
        "lede": "Благодійний фонд «Апостол». Створений 2012 року в Івано-Франківську, працюємо для людей по всій Україні.",
        "switch_label": "Мова",
        "skip": "До змісту",
        "feed": "Анонси й новини",
        "footer": "Анонси й новини Української Греко-Католицької Церкви та громади",
        "body": f"""
<section id="who" aria-labelledby="h-who"><h2 id="h-who">Хто ми</h2>
<p>Благодійна організація «Благодійний фонд „Апостол“» створена 2012 року в Івано-Франківську. Працюємо для людей
по всій Україні.</p>
<p>Найперше для нас людяність: помітити людину, якій важко, і допомогти їй. З цього виростають і решта наших справ:
ми розповідаємо про життя Церкви та громади й допомагаємо видавати книжки, які справді потрібні.</p>
</section>

<section id="what" aria-labelledby="h-what"><h2 id="h-what">Що ми робимо</h2>
<ul>
<li>Допомагаємо багатодітним родинам, сиротам і дітям з інвалідністю. Це одна з цілей, записаних у нашому статуті.</li>
<li>Підтримуємо друк потрібних книжок. Є книжки, які не стануть надто популярними й на яких не заробиш, але вони
справді потрібні. Ми збираємо кошти, щоб видати книжки, які формують свідомих українців, патріотів своєї держави,
і свідомих християн.</li>
<li>Шукаємо кошти на створення християнських програм, щоб донести Слово Боже.</li>
<li>Ведемо сайт <a href="/">apostol.ua</a> з анонсами християнських подій і заходів. Хочемо, щоб це було місце, де кожен
знайде те, що йому потрібно, і там, де потрібно: події у своєму місті, якщо вони там є.</li>
<li>Підтримуємо реколекції, зустрічі й події, що збирають громаду разом.</li>
</ul>
<p>Фонд не має на меті прибутку. Усе, що надходить, іде на статутну діяльність.</p>
</section>

<section id="mission" aria-labelledby="h-mission"><h2 id="h-mission">Місія «Апостол»</h2>
<p>Фонд — частина місії «Апостол». Його створено, щоб нести цю місію: він фінансово допомагає втілювати її
та різні її проєкти. Поруч з нами працює видавництво «Апостол»: воно видає християнські книжки
з 2006 року, і першою була «Вервиця визволення». Книжки, молитовники й вервиці є в крамниці
<a href="https://shop.apostol.ua/">shop.apostol.ua</a>.</p>
<p>На YouTube-каналі <a href="https://www.youtube.com/@apostolua">«Місія „Апостол“»</a> — роздуми над псалмами,
розмови про подружжя в циклі «Сьома тайна», молитви й музика.</p>
</section>

<section id="legal" aria-labelledby="h-legal"><h2 id="h-legal">Реквізити</h2>
<dl class="facts">
<div><dt>Повна назва</dt><dd>Благодійна організація «Благодійний фонд „Апостол“»</dd></div>
<div><dt>Код ЄДРПОУ</dt><dd>38330752</dd></div>
<div><dt>Дата реєстрації</dt><dd>7 серпня 2012 року</dd></div>
<div><dt>Адреса</dt><dd>Україна, м. Івано-Франківськ, вул. Павлика, 7/3</dd></div>
<div><dt>Керівник</dt><dd>Осадчук Іван Миколайович</dd></div>
<div><dt>Статус</dt><dd>Неприбуткова організація, внесена до Реєстру неприбуткових установ та організацій
(ознака неприбутковості 0005, рішення ДПС 2012 року)</dd></div>
</dl>
</section>

<section id="contact" aria-labelledby="h-contact"><h2 id="h-contact">Контакт</h2>
<p>Напишіть нам: <a href="mailto:{EMAIL}">{EMAIL}</a>. Будемо раді вашому листу.</p>
</section>
""",
    },
    "en": {
        "path": "about",
        "title": "About the Apostol Charitable Foundation · apostol.ua",
        "desc": "The Apostol Charitable Foundation, Ivano-Frankivsk, Ukraine: what we do, legal details and contact.",
        "toc": "On this page",
        "theme": "Light / dark theme",
        "shop": "Shop",
        "home": "apostol.ua, home page",
        "crumb": "About",
        "h1": "About the foundation",
        "lede": "The Apostol Charitable Foundation. Founded in 2012 in Ivano-Frankivsk, working for people all across Ukraine.",
        "switch_label": "Language",
        "skip": "Skip to content",
        "feed": "Events and news",
        "footer": "Announcements and news of the Ukrainian Greek Catholic Church and its community",
        "body": f"""
<section id="who" aria-labelledby="h-who"><h2 id="h-who">Who we are</h2>
<p>The Apostol Charitable Foundation was founded in 2012 in Ivano-Frankivsk, Ukraine. We work for people
all across Ukraine.</p>
<p>Humanity comes first for us: to notice a person who is going through a hard time and to help. Everything else we do
grows from this: we share the life of the Church and its community, and we help publish books that are truly needed.</p>
</section>

<section id="what" aria-labelledby="h-what"><h2 id="h-what">What we do</h2>
<ul>
<li>We help large families, orphans and children with disabilities. This is one of the purposes set out in our charter.</li>
<li>We support the printing of books that are needed. Some books will never be popular enough to make money, yet they
are truly needed. We raise funds to publish books that form conscious Ukrainians, patriots of their country,
and conscious Christians.</li>
<li>We look for funds to create Christian programmes that bring the Word of God to people.</li>
<li>We run <a href="/">apostol.ua</a>, a website with announcements of Christian events. We want it to be a place where
everyone can find what they need, where they need it: events in their own town, if there are any.</li>
<li>We support retreats, meetings and events that bring the community together.</li>
</ul>
<p>The foundation is a non-profit organization. Everything we receive goes to our charitable work.</p>
</section>

<section id="mission" aria-labelledby="h-mission"><h2 id="h-mission">The Apostol mission</h2>
<p>The foundation is part of the Apostol mission. It was created to carry this mission: it helps fund the mission
and its various projects. Alongside us works the Apostol publishing house, which has
published Christian books in Ukrainian since 2006; its first book was “The Rosary of Liberation”
(<span lang="uk">«Вервиця визволення»</span>). Books, prayer books and rosaries are available at
<a href="https://shop.apostol.ua/">shop.apostol.ua</a>.</p>
<p>The YouTube channel <a href="https://www.youtube.com/@apostolua" lang="uk">«Місія „Апостол“»</a> offers
reflections on the Psalms, conversations about marriage in the series “The Seventh Secret”, prayers and music.</p>
</section>

<section id="legal" aria-labelledby="h-legal"><h2 id="h-legal">Legal details</h2>
<dl class="facts">
<div><dt>Full legal name</dt><dd>Charitable Organization “Charitable Foundation ‘Apostol’”</dd></div>
<div><dt>Name in Ukrainian</dt><dd lang="uk">Благодійна організація «Благодійний фонд „Апостол“»</dd></div>
<div><dt>Registration number</dt><dd>38330752 (EDRPOU code)</dd></div>
<div><dt>Date of registration</dt><dd>7 August 2012</dd></div>
<div><dt>Address</dt><dd>7/3 Pavlyka St., Ivano-Frankivsk, Ukraine</dd></div>
<div><dt>Director</dt><dd>Ivan Osadchuk <span lang="uk">(Осадчук Іван Миколайович)</span></dd></div>
<div><dt>Status</dt><dd>Non-profit organization, listed in the Register of Non-Profit Institutions and Organizations
of Ukraine (non-profit code 0005, decision of the State Tax Service, 2012)</dd></div>
</dl>
</section>

<section id="contact" aria-labelledby="h-contact"><h2 id="h-contact">Contact</h2>
<p>Write to us at <a href="mailto:{EMAIL}">{EMAIL}</a>. We will be glad to hear from you.</p>
</section>
""",
    },
}

SWITCH = {"uk": "Українською", "en": "English"}

JSON_LD = json.dumps({
    "@context": "https://schema.org",
    "@type": "NGO",
    "name": "Благодійний фонд «Апостол»",
    "alternateName": "Apostol Charitable Foundation",
    "legalName": "БЛАГОДІЙНА ОРГАНІЗАЦІЯ «БЛАГОДІЙНИЙ ФОНД „АПОСТОЛ“»",
    "url": SITE + "/",
    "foundingDate": "2012-08-07",
    "taxID": "38330752",
    "email": EMAIL,
    "address": {
        "@type": "PostalAddress",
        "streetAddress": "вул. Павлика, 7/3",
        "addressLocality": "Івано-Франківськ",
        "addressCountry": "UA",
    },
    "sameAs": ["https://www.youtube.com/@apostolua"],
}, ensure_ascii=False)


def page(lang):
    p = PAGES[lang]
    url = f"{SITE}/{p['path']}/"
    alts = "".join(f'<link rel="alternate" hreflang="{l}" href="{SITE}/{q["path"]}/">' for l, q in PAGES.items())
    langs = "".join(
        f'<a class="btn{" on" if l == lang else ""}" href="/{q["path"]}/" lang="{l}" hreflang="{l}"'
        f'{" aria-current=" + chr(34) + "page" + chr(34) if l == lang else ""}>{SWITCH[l]}</a>'
        for l, q in PAGES.items())
    # зміст ліворуч збирається із заголовків тексту, щоб не вести два списки
    toc = "".join(f'<a href="#{i}">{t}</a>' for i, t in re.findall(r'<h2 id="h-(\w+)">(.*?)</h2>', p["body"]))
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{p['title']}</title>
<meta name="description" content="{p['desc']}">
<link rel="canonical" href="{url}">{alts}
<meta property="og:type" content="website"><meta property="og:url" content="{url}">
<meta property="og:title" content="{p['title']}"><meta property="og:description" content="{p['desc']}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap">
<style>{CSS}</style>
<script type="application/ld+json">{JSON_LD}</script></head><body>
<a class="skip" href="#zmist">{p['skip']}</a>
<header class="bar"><div class="wrap"><a class="logo" href="/" aria-label="{p['home']}">apostol<span class="u">.ua</span></a><span class="here">{p['crumb']}</span>
<nav>{THEME_BTN.format(label=p['theme'])}<a class="btn" href="/magazyn/">{p['shop']}</a></nav></div></header>
<div class="wrap head"><h1>{p['h1']}</h1><p>{p['lede']}</p>
<nav class="langs" aria-label="{p['switch_label']}">{langs}</nav></div>
<div class="wrap main"><nav class="toc" aria-label="{p['toc']}"><b>{p['toc']}</b>{toc}</nav>
<main class="prose" id="zmist">{p['body']}</main></div>
<footer><div class="wrap"><span>{p['footer']}</span><span><a href="/">{p['feed']}</a> · {COPY}</span></div></footer>
{THEME_JS}</body></html>
"""


if __name__ == "__main__":
    for lang, p in PAGES.items():
        write(ROOT / p["path"] / "index.html", page(lang))
