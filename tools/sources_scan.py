"""Що нового на сайтах бази джерел (data/sources.json) від минулого разу.

Запуск:  python3 tools/sources_scan.py            — прочитати всі сайти, показати нові рядки й нові посилання
         python3 tools/sources_scan.py --accept   — запам'ятати прочитане як «уже бачив» (після того, як звіт розібрано)

Читає головну сторінку кожного джерела і сторінку подій (поле events). Соцмережі без входу не читаються.
Пам'ять лежить у tools/cache/sources_seen.json, свіже прочитане — у tools/cache/sources_new.json.
Поки не сказано --accept, нове лишається новим: якщо розбір урветься, завтра воно з'явиться знову.
"""
import concurrent.futures as cf
import html
import json
import pathlib
import re
import sys
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
SEEN, NEW = (ROOT / "tools" / "cache" / n for n in ("sources_seen.json", "sources_new.json"))
UA = {"User-Agent": "Mozilla/5.0 (site-check)"}
MAX_LINES = 60  # на одне джерело у звіті
KEEP = 4000  # скільки останніх рядків пам'ятати на сторінку


def read(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r:
        page = r.read(1500000).decode(r.headers.get_content_charset() or "utf-8", "replace")
    page = re.sub(r"(?is)<(script|style|noscript|svg)\b.*?</\1>|<!--.*?-->", " ", page)
    links = {urllib.parse.urljoin(url, html.unescape(h)).split("#")[0] for h in re.findall(r'(?i)<a\b[^>]*?href=["\']([^"\']+)', page)}
    text = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?i)<(br|/p|/div|/li|/h\d|/tr|/td|/a|/section|/article)\b[^>]*>", "\n", page)))
    lines = [" ".join(x.split()) for x in text.split("\n")]
    return list(dict.fromkeys(x for x in lines if len(x) > 11)), sorted(x for x in links if x.startswith("http"))


def scan(job):
    try:
        return job, read(job[1]), ""
    except Exception as err:
        return job, None, str(err)[:80]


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
        for (s, url), got, err in ex.map(scan, jobs):
            if got is None:
                failed.append(f"{s['name']} — {url} ({err})")
                continue
            fresh[url] = {"lines": got[0], "links": got[1]}
            if url not in seen:
                first += 1
                continue
            lines = [x for x in got[0] if x not in set(seen[url]["lines"])]
            links = [x for x in got[1] if x not in set(seen[url]["links"])]
            if lines or links:
                changed += 1
                print(f"\n## [{s['level']}] {s['name']} — {url}")
                print("\n".join("  " + x[:400] for x in lines[:MAX_LINES]))
                print("\n".join("  → " + x for x in links[:MAX_LINES]))
                cut = max(0, len(lines) - MAX_LINES) + max(0, len(links) - MAX_LINES)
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
