"""Перевірка бази джерел анонсів (data/sources.json).

Запуск: python3 tools/sources_check.py
Для кожного джерела відкриває сайт і сторінку подій, каже, що не відкрилося,
і показує соцмережі, на які посилається сам сайт, але яких ще немає в базі.
Нічого не змінює — лише друкує звіт. Код виходу 1, якщо є біда.
"""
import concurrent.futures as cf
import json
import pathlib
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
UA = {"User-Agent": "Mozilla/5.0 (site-check)"}
SOCIAL = re.compile(r'https?://(?:www\.|m\.)?(?:facebook\.com|instagram\.com|youtube\.com|tiktok\.com|t\.me)/[^\s"\'<>\\)]+')
NOISE = re.compile(r"sharer|share|/tr\?|plugins|intent|embed|/watch|playlist|/live|fbml|/p/[\w-]{6,}/?$")
LEVELS, REQUIRED = {"A", "B", "C"}, ("id", "name", "type", "level", "country", "url", "social")


def key(u):
    """Одна й та сама сторінка з www, слешем чи хвостом ?igshid — це той самий запис."""
    return re.sub(r"^https?://(www\.|m\.)?", "", u.split("?")[0].split("#")[0]).rstrip("/").lower()


def fetch(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=25) as r:
        return r.read(700000).decode("utf-8", "replace")


def check(s):
    out = []
    try:
        page = fetch(s["url"])
    except Exception as err:
        return [f"сайт не відкрився: {s['url']} ({str(err)[:70]})"]
    if s.get("events"):
        try:
            fetch(s["events"])
        except Exception as err:
            out.append(f"сторінка подій не відкрилася: {s['events']} ({str(err)[:70]})")
    have = {key(u) for u in s["social"]}
    new = sorted({u for u in SOCIAL.findall(page) if not NOISE.search(u) and key(u) not in have and "?id=" not in u}, key=key)
    seen = set()
    for u in new:
        if key(u) not in seen:
            seen.add(key(u))
            out.append(f"на сайті є соцмережа, якої немає в базі: {u}")
    return out


def main():
    d = json.loads((ROOT / "data" / "sources.json").read_text(encoding="utf-8"))
    src, bad, ids = d["sources"], 0, set()
    for s in src:
        miss = [k for k in REQUIRED if k not in s]
        if miss or s.get("level") not in LEVELS or s.get("type") not in d["types"] or s["id"] in ids:
            print(f"ПОМИЛКА запису {s.get('id')}: бракує {miss} або невідомий рівень/тип, або повтор id")
            bad += 1
        ids.add(s.get("id"))
    with cf.ThreadPoolExecutor(8) as ex:
        for s, notes in zip(src, ex.map(check, src)):
            hard = [n for n in notes if "не відкри" in n]
            bad += len(hard)
            print(("БІДА  " if hard else "гаразд") + f" [{s['level']}] {s['name']}")
            for n in notes:
                print("        " + n)
    print(f"\nДжерел: {len(src)}; бід: {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
