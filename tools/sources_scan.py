"""Що нового на сайтах бази джерел (data/sources.json) від минулого разу.

Запуск:  python3 tools/sources_scan.py            — прочитати всі сайти, показати нові рядки й нові посилання
         python3 tools/sources_scan.py --accept   — запам'ятати прочитане як «уже бачив» (після того, як звіт розібрано)

Читає головну сторінку кожного джерела і сторінку подій (поле events). Соцмережі без входу не читаються.
Бюлетені у PDF читає теж: і ті, що стоять у полі events, і нові посилання на .pdf зі сторінок джерела
(текст дістає PDFKit, тому лише на Mac; скан без тексту потрапляє до «НЕ ВІДКРИЛОСЯ» — відкрити очима).
Пам'ять лежить у tools/cache/sources_seen.json, свіже прочитане — у tools/cache/sources_new.json.
Поки не сказано --accept, нове лишається новим: якщо розбір урветься, завтра воно з'явиться знову.
"""
import concurrent.futures as cf
import html
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
SEEN, NEW = (ROOT / "tools" / "cache" / n for n in ("sources_seen.json", "sources_new.json"))
UA = {"User-Agent": "Mozilla/5.0 (site-check)"}
MAX_LINES = 60  # на одне джерело у звіті
MAX_LINES_PDF = 250  # бюлетень довгий, а оголошення часто на останній сторінці
MAX_PDF = 40_000_000
PDF_TEXT = """ObjC.import("Quartz"); function run(a) {
  const d = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(a[0])); return d.isNil() ? "" : d.string.js }"""
KEEP = 4000  # скільки останніх рядків пам'ятати на сторінку


def is_pdf(url):
    return urllib.parse.urlparse(url).path.lower().endswith(".pdf")


def tidy(text):
    return list(dict.fromkeys(x for x in (" ".join(l.split()) for l in text.split("\n")) if len(x) > 11))


def pdf_lines(data):
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(data)
        f.flush()
        r = subprocess.run(["osascript", "-l", "JavaScript", "-e", PDF_TEXT, f.name], capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise RuntimeError("PDF: " + r.stderr.strip()[-60:])
    lines = tidy(r.stdout)
    if not lines:
        raise RuntimeError("PDF без тексту або пошкоджений")
    return lines


def read(url):
    # у посиланнях трапляються кирилиця й пробіли — кодуємо, вже закодоване не чіпаємо
    req = urllib.request.Request(urllib.parse.quote(url, safe=":/?#[]@!$&'()*+,;=%~"), headers=UA)
    with urllib.request.urlopen(req, timeout=25) as r:
        data = r.read(1500000)
        if data.startswith(b"%PDF"):
            data += r.read(MAX_PDF)
            return pdf_lines(data), []
        page = data.decode(r.headers.get_content_charset() or "utf-8", "replace")
    page = re.sub(r"(?is)<(script|style|noscript|svg)\b.*?</\1>|<!--.*?-->", " ", page)
    links = {urllib.parse.urljoin(url, html.unescape(h)).split("#")[0] for h in re.findall(r'(?i)<a\b[^>]*?href=["\']([^"\']+)', page)}
    text = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?i)<(br|/p|/div|/li|/h\d|/tr|/td|/a|/section|/article)\b[^>]*>", "\n", page)))
    return tidy(text), sorted(x for x in links if x.startswith("http"))


def scan(job, seen):
    """Сторінка разом із текстом нових PDF, на які вона посилається. Третє — перелік невдач."""
    url = job[1]
    try:
        lines, links = read(url)
    except Exception as err:
        return job, None, [(url, str(err)[:80])]
    bad = []
    if url in seen:  # уперше прочитана сторінка — це архів, а не новини
        for link in [x for x in links if is_pdf(x) and x not in set(seen[url]["links"])]:
            try:
                lines += read(link)[0]
            except Exception as err:
                bad.append((link, str(err)[:80]))
    return job, (list(dict.fromkeys(lines)), links), bad


def load(f):
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def main():
    seen = load(SEEN)
    if "--accept" in sys.argv:
        fresh = load(NEW)
        for url, now in fresh.items():
            old = seen.get(url, {"lines": [], "links": []})
            # старі рядки лишаємо: на сторінках вони зникають і повертаються
            seen[url] = {k: list(dict.fromkeys(now[k] + old[k]))[:KEEP] for k in ("lines", "links")}
        SEEN.parent.mkdir(exist_ok=True)
        SEEN.write_text(json.dumps(seen, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        NEW.unlink(missing_ok=True)
        print(f"Запам'ятав сторінок: {len(fresh)}")
        return 0
    src = json.loads((ROOT / "data" / "sources.json").read_text(encoding="utf-8"))["sources"]
    jobs = [(s, u) for s in src for u in dict.fromkeys([s.get("events"), s["url"]]) if u and "youtube.com" not in u]
    fresh, failed, first, changed = {}, [], 0, 0
    with cf.ThreadPoolExecutor(8) as ex:
        for (s, url), got, bad in ex.map(lambda j: scan(j, seen), jobs):
            failed += [f"{s['name']} — {u} ({err})" for u, err in bad]
            if got is None:
                continue
            fresh[url] = {"lines": got[0], "links": got[1]}
            if url not in seen:
                first += 1
                continue
            lines = [x for x in got[0] if x not in set(seen[url]["lines"])]
            links = [x for x in got[1] if x not in set(seen[url]["links"])]
            if lines or links:
                changed += 1
                top = MAX_LINES_PDF if is_pdf(url) or any(map(is_pdf, links)) else MAX_LINES
                print(f"\n## [{s['level']}] {s['name']} — {url}")
                print("\n".join("  " + x[:400] for x in lines[:top]))
                print("\n".join("  → " + x for x in links[:MAX_LINES]))
                cut = max(0, len(lines) - top) + max(0, len(links) - MAX_LINES)
                if cut:
                    print(f"  … ще {cut}, відкрити сторінку")
    NEW.parent.mkdir(exist_ok=True)
    NEW.write_text(json.dumps(fresh, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nСторінок: {len(jobs)}; з новим: {changed}; прочитано вперше: {first}; не відкрилися: {len(failed)}")
    for f in failed:
        print("  НЕ ВІДКРИЛОСЯ: " + f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
