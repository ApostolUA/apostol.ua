#!/usr/bin/env python3
"""Генерує сторінку «Про фонд»: /pro-fond/ (українською) і /about/ (англійською).

Запуск з кореня репозиторію:  python3 tools/build_about.py
Вигляд (CSS, знак ©) береться з tools/build.py, щоб сторінка не розходилась зі стрічками.
Текст — нижче, у PAGES. Джерела фактів: ЄДР, статут 2016 року, shop.apostol.ua/o-nas/,
YouTube-канал «Місія „Апостол“». Чернетка з поясненнями: ../Сайт/Про фонд.md
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build import CSS, COPY, ROOT, write  # noqa: E402

SITE = "https://apostol.ua"
EMAIL = "ivan@apostol.ua"

EXTRA_CSS = """
.prose{display:grid;gap:2.4rem;margin-bottom:2.5rem}
.prose section{display:grid;gap:.9rem}
.prose h2{font-family:var(--f-display);font-weight:400;font-size:clamp(1.6rem,5.5vw,2.1rem)}
.prose p,.prose li{max-width:38rem}
.prose ul{margin:0;padding-left:1.2rem;display:grid;gap:.5rem}
.prose li::marker{color:var(--gold)}
.prose a{text-decoration-color:var(--gold);text-underline-offset:.15em}
.prose a:focus-visible,footer a:focus-visible{outline:3px solid var(--gold);outline-offset:2px}
.skip{position:absolute;left:-999px;top:0;background:#e3c47c;color:#1d1a2b;padding:.5rem .9rem;font-family:var(--f-ui);z-index:2}
.skip:focus{left:0}
.facts{margin:0;display:grid;gap:.7rem}
.facts div{display:grid;gap:.1rem}
.facts dt{font-family:var(--f-ui);font-size:.78rem;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);font-weight:600}
.facts dd{margin:0;font-size:1.05rem}
@media (min-width:36rem){.facts div{grid-template-columns:13rem 1fr;gap:1rem;align-items:baseline}}
"""

PAGES = {
    "uk": {
        "path": "pro-fond",
        "title": "Про фонд «Апостол» · apostol.ua",
        "desc": "Благодійний фонд «Апостол» з Івано-Франківська: що ми робимо, реквізити й контакт.",
        "crumbs_label": "Розділи",
        "crumb": "Про фонд",
        "h1": "Про фонд",
        "lede": "Благодійний фонд «Апостол» з Івано-Франківська. Працюємо з 2012 року.",
        "switch_label": "Мова",
        "skip": "До змісту",
        "feed": "Анонси й новини",
        "footer": "Анонси й новини Української Греко-Католицької Церкви та громади",
        "body": f"""
<section aria-labelledby="h-who"><h2 id="h-who">Хто ми</h2>
<p>Ми — благодійний фонд з Івано-Франківська. Працюємо з 2012 року, щоб людям було де почути добре слово,
знайти підтримку і зростати у вірі.</p>
<p>Нам близька проста думка: віра живе там, де про людину дбають. Тому ми підтримуємо духовні, культурні
й освітні починання громад, розповідаємо про життя Церкви і допомагаємо тим, кому зараз важко.</p>
</section>

<section aria-labelledby="h-what"><h2 id="h-what">Що ми робимо</h2>
<ul>
<li>Ведемо сайт <a href="/">apostol.ua</a> з анонсами й новинами Української Греко-Католицької Церкви та громади.</li>
<li>Підтримуємо реколекції, зустрічі й події, що збирають громаду разом.</li>
<li>Допомагаємо багатодітним родинам, сиротам і дітям з інвалідністю. Це одна з цілей, записаних у нашому статуті.</li>
</ul>
<p>Фонд не має на меті прибутку. Усе, що надходить, іде на статутну діяльність.</p>
</section>

<section aria-labelledby="h-mission"><h2 id="h-mission">Місія «Апостол»</h2>
<p>Фонд — частина місії «Апостол». Поруч з нами працює видавництво «Апостол»: воно видає християнські книжки
з 2006 року, і першою була «Вервиця визволення». Книжки, молитовники й вервиці є в крамниці
<a href="https://shop.apostol.ua/">shop.apostol.ua</a>.</p>
<p>На YouTube-каналі <a href="https://www.youtube.com/@apostolua">«Місія „Апостол“»</a> — роздуми над псалмами,
розмови про подружжя в циклі «Сьома тайна», молитви й музика.</p>
</section>

<section aria-labelledby="h-legal"><h2 id="h-legal">Реквізити</h2>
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

<section aria-labelledby="h-contact"><h2 id="h-contact">Контакт</h2>
<p>Напишіть нам: <a href="mailto:{EMAIL}">{EMAIL}</a>. Будемо раді вашому листу.</p>
</section>
""",
    },
    "en": {
        "path": "about",
        "title": "About the Apostol Charitable Foundation · apostol.ua",
        "desc": "The Apostol Charitable Foundation, Ivano-Frankivsk, Ukraine: what we do, legal details and contact.",
        "crumbs_label": "Sections",
        "crumb": "About",
        "h1": "About the foundation",
        "lede": "The Apostol Charitable Foundation, Ivano-Frankivsk, Ukraine. Working since 2012.",
        "switch_label": "Language",
        "skip": "Skip to content",
        "feed": "Events and news",
        "footer": "Announcements and news of the Ukrainian Greek Catholic Church and its community",
        "body": f"""
<section aria-labelledby="h-who"><h2 id="h-who">Who we are</h2>
<p>We are a charitable foundation based in Ivano-Frankivsk, Ukraine. Since 2012 we have worked so that people
have a place to hear a good word, find support and grow in faith.</p>
<p>We believe that faith lives where people are cared for. So we support spiritual, cultural and educational
initiatives in our communities, share the life of the Church, and help those who are going through a hard time.</p>
</section>

<section aria-labelledby="h-what"><h2 id="h-what">What we do</h2>
<ul>
<li>We run <a href="/">apostol.ua</a>, a website with announcements and news of the Ukrainian Greek Catholic Church
and its community.</li>
<li>We support retreats, meetings and events that bring the community together.</li>
<li>We help large families, orphans and children with disabilities. This is one of the purposes set out in our charter.</li>
</ul>
<p>The foundation is a non-profit organization. Everything we receive goes to our charitable work.</p>
</section>

<section aria-labelledby="h-mission"><h2 id="h-mission">The Apostol mission</h2>
<p>The foundation is part of the Apostol mission. Alongside us works the Apostol publishing house, which has
published Christian books in Ukrainian since 2006; its first book was “The Rosary of Liberation”
(<span lang="uk">«Вервиця визволення»</span>). Books, prayer books and rosaries are available at
<a href="https://shop.apostol.ua/">shop.apostol.ua</a>.</p>
<p>The YouTube channel <a href="https://www.youtube.com/@apostolua" lang="uk">«Місія „Апостол“»</a> offers
reflections on the Psalms, conversations about marriage in the series “The Seventh Secret”, prayers and music.</p>
</section>

<section aria-labelledby="h-legal"><h2 id="h-legal">Legal details</h2>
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

<section aria-labelledby="h-contact"><h2 id="h-contact">Contact</h2>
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
    chips = "".join(
        f'<a class="chip{" on" if l == lang else ""}" href="/{q["path"]}/" lang="{l}" hreflang="{l}"'
        f'{" aria-current=" + chr(34) + "page" + chr(34) if l == lang else ""}>{SWITCH[l]}</a>'
        for l, q in PAGES.items())
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{p['title']}</title>
<meta name="description" content="{p['desc']}">
<link rel="canonical" href="{url}">{alts}
<meta property="og:type" content="website"><meta property="og:url" content="{url}">
<meta property="og:title" content="{p['title']}"><meta property="og:description" content="{p['desc']}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Ruslan+Display&family=Alegreya:ital,wght@0,400;0,500;0,700;1,400;1,500&family=Fira+Sans:wght@400;500;600&display=swap">
<style>{CSS}{EXTRA_CSS}</style>
<script type="application/ld+json">{JSON_LD}</script></head><body>
<a class="skip" href="#zmist">{p['skip']}</a>
<header class="hero"><div class="wrap">
<nav class="crumbs" aria-label="{p['crumbs_label']}"><a href="/">apostol.ua</a><span>/</span><span>{p['crumb']}</span></nav>
<h1>{p['h1']}</h1><p class="lede">{p['lede']}</p>
<nav class="chips" aria-label="{p['switch_label']}">{chips}</nav>
</div></header>
<main class="wrap" id="zmist"><div class="prose">{p['body']}</div></main>
<footer><div class="wrap"><span>{p['footer']}</span><span><a href="/ca/">{p['feed']}</a> · {COPY}</span></div></footer>
</body></html>
"""


if __name__ == "__main__":
    for lang, p in PAGES.items():
        write(ROOT / p["path"] / "index.html", page(lang))
