#!/usr/bin/env python3
"""Генерує сторінку «Про фонд»: /pro-fond/ (українською) і /about/ (англійською).

Запуск з кореня репозиторію:  python3 tools/build_about.py
Вигляд повторює головну apostol.ua (index.html): ті самі кольори, шрифт Manrope, верхня смуга з логотипом,
світла й темна тема. Стилі сторінки нижче, у CSS; знак © береться з tools/build.py.
Текст — нижче, у PAGES. Джерела фактів: ЄДР, статут 2016 року, shop.apostol.ua/o-nas/,
YouTube-канал «Місія „Апостол“». Чернетка з поясненнями: ../Сайт/Про фонд.md
"""
import json
import os
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build import COPY, ROOT, write  # noqa: E402

SITE = "https://apostol.ua"
# Спільна адреса фонду для розділу «Контакт» (особистих адрес на сторінці не показуємо).
EMAIL = "news@apostol.ua"
# Ключ форми «Контакт» (web3forms.com): листи з форми йдуть на пошту, до якої прив'язано ключ.
# Сам ключ не таємний. Поки ключа немає, у «Контакті» стоїть лише адреса, без форми.
FORM_KEY = os.environ.get("ABOUT_FORM_KEY", "")
FORM_URL = "https://api.web3forms.com/submit"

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
[hidden]{display:none!important}
.prose section{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:clamp(18px,3.5vw,28px);display:grid;gap:14px;scroll-margin-top:16px}
.prose h2{font-weight:800;font-size:clamp(20px,3.4vw,24px);line-height:1.25;letter-spacing:-.01em}
.prose p,.prose li{max-width:44rem}
.prose ul{padding-left:1.2rem;display:grid;gap:8px}
.prose li::marker{color:var(--blue)}
.prose a{font-weight:600;text-underline-offset:.15em}
.form{display:grid;gap:14px;max-width:34rem}
.form label{display:grid;gap:6px;font-weight:600;font-size:14px}
.form input,.form textarea{font:inherit;font-weight:400;font-size:16px;color:var(--fg);background:var(--bg);border:1px solid var(--line);border-radius:10px;padding:10px 12px;width:100%}
.form textarea{min-height:9rem;resize:vertical}
.form .hp{display:none}
.form button{justify-self:start;border:0;cursor:pointer;padding:10px 20px;font-size:15px}
.form button:disabled{opacity:.6;cursor:default}
.form .err{color:#c62828;font-weight:600}.dark .form .err{color:#ff8a80}
.sent{font-weight:700}
.fotos{display:grid;gap:12px;margin:0}
@media (min-width:36rem){.fotos.two{grid-template-columns:1fr 1fr}}
.fotos figure{margin:0;display:grid;gap:6px}
.fotos:not(.two){max-width:34rem}
.fotos:not(.two){max-width:34rem}
.fotos img{width:100%;aspect-ratio:3/2;object-fit:cover;border-radius:10px;display:block;background:var(--card-2)}
.fotos figcaption{font-size:14px;color:var(--muted)}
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


def fotos(*items):
    """Фото з теки pro-fond/foto/: пари (файл без .jpg, підпис). Збірка падає, якщо файла немає."""
    out = []
    for name, cap in items:
        if not (ROOT / "pro-fond" / "foto" / f"{name}.jpg").is_file():
            raise SystemExit(f"Немає фото pro-fond/foto/{name}.jpg")
        out.append(f'<figure><img src="/pro-fond/foto/{name}.jpg" alt="{cap}" loading="lazy" decoding="async">'
                   f'<figcaption>{cap}</figcaption></figure>')
    return f'<div class="fotos{" two" if len(items) > 1 else ""}">{"".join(out)}</div>'


PAGES = {
    "uk": {
        "path": "pro-fond",
        "title": "Про фонд «Апостол» · apostol.ua",
        "desc": "Благодійний фонд «Апостол» з Івано-Франківська: хто ми, наша історія, книжки, телестудія, великі події, реквізити й контакт.",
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
<p>Благодійна Організація Благодійний Фонд Апостол створена 2012 року в Івано-Франківську. Працюємо для людей
по всій Україні.</p>
<p>Найперше для нас людяність: помітити людину, якій важко, і допомогти їй. У нашому статуті це записано так:
служити Богові, людям та Україні. Серед наших цілей підтримка багатодітних родин, сиріт і дітей з інвалідністю,
допомога українцям удома й за кордоном.</p>
<p>Благодійний фонд «Апостол» є вагомою частиною місії «Апостол» і допомагає реалізовувати різні проєкти.
Місія — це миряни й священники, які разом видають книжки, знімають програми й фільми, навчають і збирають людей.
Фонд шукає на це кошти. Нижче розповідаємо, що з цього виросло за двадцять років.</p>
</section>

<section id="start" aria-labelledby="h-start"><h2 id="h-start">Як усе почалося</h2>
<p>Усе почалося з телефонного дзвінка з Бразилії: нам запропонували видати книжку «Вервиця визволення» Реґіса та
Майзи Кастро. 2006 року в Івано-Франківську, з благословення владики Софрона Мудрого, з'явилося видавництво
«Апостол», і ця книжка стала першою. Вона одразу стала бестселером і дала видавництву стати на ноги.</p>
{fotos(("vydavnytstvo-knyharnia","Зустріч видавництва з читачами в книгарні"))}
<p>У жовтні 2008 року запрацювала телестудія, а першою постійною програмою стали «Знаки часу». Був день, коли
команда спитала себе, чи програма житиме далі. Через п'ять хвилин перший спонсор сказав «так».</p>
<p>2011 року додався журнал «Слово». А щоб до творення журналу, книжок і програм могли долучитися всі небайдужі,
2012 року з'явився благодійний фонд.</p>
</section>

<section id="books" aria-labelledby="h-books"><h2 id="h-books">Книжки, на яких не заробиш</h2>
<p>Є книжки, які не стануть надто популярними й на яких не заробиш, але вони справді потрібні. Фонд збирає кошти,
щоб такі книжки вийшли: ті, що формують свідомих українців, патріотів своєї держави, і свідомих християн.</p>
<p>За двадцять років у видавництві вийшло близько 200 книжок і брошур. 35 із них написали українські автори, решту
перекладено з англійської, польської, німецької, італійської та іспанської мов.</p>
<p>Журнал «Споконвіку було Слово», коротко «Слово», виходив із 2011 року шість разів на рік. Він розповідав про
віру просто й цікаво, як про щось близьке кожній людині, і мав читачів в Україні, Європі й Америці. З 2015 року
журнал передано Медіа-центру архієпархії.</p>
{fotos(("zhurnal-slovo","Розмова про журнал «Слово»"))}
</section>

<section id="tv" aria-labelledby="h-tv"><h2 id="h-tv">Телестудія і християнські відео</h2>
<p>Ми шукаємо кошти на християнські програми, щоб донести Слово Боже. Телестудія «Апостол» робить це з 2008 року.</p>
{fotos(("telestudiia-2016","У телестудії «Апостол», 2016 рік"),("telestudiia-zala","Телестудія знімає зустріч у залі"))}
<ul>
<li>«Благословення» (спершу «Днесь»): щоденна програма, понад 1600 випусків за 2011–2020 роки.</li>
<li>«Знаки часу»: понад 160 програм.</li>
<li>«Жива віра»: 49 програм.</li>
<li>«Ангел нашої вулиці»: 28 дитячих програм, які ми робили разом із театр-студією Primavera.</li>
<li>«Молитовний майдан»: десять днів прямих трансляцій молитви 2014 року.</li>
</ul>
<p>Окрема сторінка нашої історії — фільм-портрет «Під покровом Божого Провидіння» про владику Софрона Мудрого.
Його презентували в кінотеатрі «Люм'єр» за присутності Патріарха Святослава і Митрополита Володимира, потім
у філармонії, а далі показували в парафіях архієпархії.</p>
<p>Ще ми зняли шість фільмів про парафії «Жива парафія — місце зустрічі з живим Христом», документальні фільми
«90 років під опікою Богородиці» і «Дар любові», документально-художні «Засуджена» та «Евакуйовані назавжди».</p>
<p>Сьогодні на YouTube-каналі <a href="https://www.youtube.com/@apostolua">«Місія „Апостол“»</a> понад 2200 відео.
2026 року телестудія повернулася до зйомок: вийшли цикл про подружжя «Сьома тайна» і відеороздуми над псалмами.</p>
</section>

<section id="events" aria-labelledby="h-events"><h2 id="h-events">Великі події</h2>
<p><b>Рік митрополита Андрея Шептицького.</b> До 150-річчя Митрополита ми запропонували проголосити 2015 рік
на Івано-Франківщині роком Андрея Шептицького і склали план заходів. Видали церковний календар і настільний збірник
«30 днів з великим Митрополитом», провели лекції й зустрічі з учителями та старшокласниками, записали цикл
радіопередач «Світильник духа», організували святочну академію «Не убий».</p>
<p><b>Фестиваль «Книги від святого Миколая».</b> 2013 і 2014 року ми були співорганізаторами цього всеукраїнського
фестивалю. Улітку проводили ще й фестиваль дитячої духовної книги.</p>
<p><b>Форуми «Церква і журналістика».</b> Чотири роки поспіль ми збирали працівників ЗМІ на розмову: «Образ Церкви
у ЗМІ» (2015), «Цінність людського життя» (2016), «Гендерна ідеологія: загрози і виклики» (2017), «Слово, правда,
фейк» (2018).</p>
{fotos(("festyval-mykolaia","Фестиваль «Книги від святого Миколая»"),("forum-2016","Форум «Церква і журналістика», 2016 рік"))}
</section>

<section id="city" aria-labelledby="h-city"><h2 id="h-city">Для міста, шкіл і молоді</h2>
<p>Театр-студія Primavera, створена 2014 року, збирала довкола сцени дітей різного віку. Виставу «Ковчег Ноя» вона
показала молодшим класам шкіл Івано-Франківська, а для старшокласників підготувала великопосні роздуми.</p>
<p>У кіношколі «В кадрі» (2015–2019) учні опановували акторську майстерність, сценічну мову й пластику та знімалися
в наших програмах і фільмах. Школа християнської журналістики (2015–2017) мала два випуски. 2018 року з'явилися
школи для підлітків: «Жасінта» для дівчат і «Даниїл» для хлопців. Двічі ми провели квест «Блаженні милосердні».</p>
{fotos(("festyval-dytiachoi-knyhy","Вистава на фестивалі дитячої книги"),("shkola-zhurnalistyky","Учасники Школи християнської журналістики"))}
</section>

<section id="today" aria-labelledby="h-today"><h2 id="h-today">Чим живемо сьогодні</h2>
<p>Ведемо сайт <a href="/">apostol.ua</a> з анонсами християнських подій і заходів. Хочемо, щоб це було місце, де
кожен знайде те, що йому потрібно, і там, де потрібно: події у своєму місті, якщо вони там є.</p>
<p>Онлайн працює <a href="https://bibleschool.apostol.ua/">Біблійна школа «Апостол»</a>, заснована 2020 року. Курс
«Жінки благодаті» почався 2018 року в Івано-Франківську, а тепер діє для українок у кількох країнах. Того ж року
з'явилася майстерня вервиць ручної роботи Angel Lines. Книжки, молитовники й вервиці є в крамниці
<a href="https://shop.apostol.ua/">shop.apostol.ua</a>.</p>
<p>У пандемію і в роки великої війни зйомки майже зупинилися, і ми перейшли туди, де опинилися люди: в онлайн-курси,
вебінари й книжки. 2026 року місія «Апостол» відзначила двадцять років.</p>
{fotos(("sviatkuvannia-20-rokiv-2026","Святкування двадцятиріччя місії, серпень 2026 року"),("zhinky-blahodati","Учасниці курсу «Жінки благодаті»"))}
<p>Фонд не має на меті прибутку. Усе, що надходить, іде на статутну діяльність.</p>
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
""",
        "form": {"h": "Контакт", "intro": "Напишіть нам: {mail}. Будемо раді вашому листу.", "name": "Ваше ім'я",
                 "email": "Ваша пошта, щоб ми могли відповісти", "msg": "Повідомлення", "send": "Надіслати",
                 "sending": "Надсилаю…", "ok": "Дякуємо! Лист надіслано. Відповімо на вашу пошту.",
                 "fail": "Не вдалося надіслати лист. Спробуйте ще раз трохи згодом.",
                 "subject": "Лист зі сторінки «Про фонд»"},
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
<p>The Apostol Charitable Foundation is an important part of the Apostol mission and helps carry out its various
projects. Alongside us works the Apostol publishing house, which has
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
""",
        "form": {"h": "Contact", "intro": "Write to us at {mail}. We will be glad to hear from you.", "name": "Your name",
                 "email": "Your email, so that we can reply", "msg": "Message", "send": "Send",
                 "sending": "Sending…", "ok": "Thank you! Your message has been sent. We will reply to your email.",
                 "fail": "The message could not be sent. Please try again a little later.",
                 "subject": "Message from the About page"},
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


def contact(f):
    """Розділ «Контакт»: адреса фонду, а коли є ключ, ще й форма. Перевірка полів: у браузері (required,
    type=email) і на боці сервісу. Після успіху форму замінює подяка, тож той самий лист двічі не піде."""
    intro = f["intro"].format(mail=f'<a href="mailto:{EMAIL}">{EMAIL}</a>')
    head = f'''
<section id="contact" aria-labelledby="h-contact"><h2 id="h-contact">{f['h']}</h2>
<p>{intro}</p>'''
    if not FORM_KEY:
        return head + "\n</section>\n"
    return head + f"""
<form class="form" id="form" action="{FORM_URL}" method="post">
<input type="hidden" name="access_key" value="{FORM_KEY}"><input type="hidden" name="subject" value="{f['subject']}">
<input type="checkbox" name="botcheck" class="hp" tabindex="-1" autocomplete="off">
<label>{f['name']}<input name="name" required maxlength="100" autocomplete="name"></label>
<label>{f['email']}<input name="email" type="email" required maxlength="200" autocomplete="email"></label>
<label>{f['msg']}<textarea name="message" required minlength="5" maxlength="5000"></textarea></label>
<button class="btn on" type="submit">{f['send']}</button>
<p class="err" id="form-err" role="alert" hidden>{f['fail']}</p>
</form>
<p class="sent" id="form-ok" role="status" hidden>{f['ok']}</p>
</section>
<script>(function(){{var f=document.getElementById('form'),b=f.querySelector('button'),e=document.getElementById('form-err');
f.addEventListener('submit',function(ev){{ev.preventDefault();
var d=Object.fromEntries(new FormData(f));for(var k in d)d[k]=String(d[k]).trim();
if(!d.name||!d.message){{f.reportValidity();return}}
b.disabled=true;b.textContent={json.dumps(f['sending'], ensure_ascii=False)};e.hidden=true;
fetch(f.action,{{method:'POST',headers:{{'Content-Type':'application/json',Accept:'application/json'}},body:JSON.stringify(d)}})
.then(function(r){{return r.json().then(function(j){{if(!r.ok||!j.success)throw 0}})}})
.then(function(){{f.hidden=true;document.getElementById('form-ok').hidden=false}})
.catch(function(){{e.hidden=false;b.disabled=false;b.textContent={json.dumps(f['send'], ensure_ascii=False)}}})}})}})()</script>
"""


def page(lang):
    p = PAGES[lang]
    body = p["body"] + contact(p["form"])
    url = f"{SITE}/{p['path']}/"
    alts = "".join(f'<link rel="alternate" hreflang="{l}" href="{SITE}/{q["path"]}/">' for l, q in PAGES.items())
    langs = "".join(
        f'<a class="btn{" on" if l == lang else ""}" href="/{q["path"]}/" lang="{l}" hreflang="{l}"'
        f'{" aria-current=" + chr(34) + "page" + chr(34) if l == lang else ""}>{SWITCH[l]}</a>'
        for l, q in PAGES.items())
    # зміст ліворуч збирається із заголовків тексту, щоб не вести два списки
    toc = "".join(f'<a href="#{i}">{t}</a>' for i, t in re.findall(r'<h2 id="h-(\w+)">(.*?)</h2>', body))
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
<main class="prose" id="zmist">{body}</main></div>
<footer><div class="wrap"><span>{p['footer']}</span><span><a href="/">{p['feed']}</a> · {COPY}</span></div></footer>
{THEME_JS}</body></html>
"""


if __name__ == "__main__":
    if not FORM_KEY:
        print("УВАГА: ключа форми немає (FORM_KEY), у «Контакті» лише адреса, без форми.")
    for lang, p in PAGES.items():
        write(ROOT / p["path"] / "index.html", page(lang))
