"""Розділ «Відео» на головній: збирає нові відео з каналів бази джерел.

Запуск: python3 tools/videos.py
Бере з data/sources.json джерела з позначкою "video" (адреса каналу YouTube),
через yt-dlp (без ключа) читає останні відео й добірки, визначає тему
і пише data/videos.json та список VIDEOS у index.html (між мітками VIDEOS).
Якщо YouTube не відповів для каналу — його старі відео лишаються як були.
Дати YouTube тут віддає приблизно («7 місяців тому»), тому на сайті показуємо місяць і рік.
"""
import datetime
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PER_CHANNEL = 300
HIDDEN = ("[Private video]", "[Deleted video]")
OTHER = "Віра і життя"
TOPICS = ["Святе Письмо", "Слово і благословення на день", "Богослужіння", "Подружжя і сім'я", OTHER,
          "Книжки і видавництво", "Музика і фільми", "Новини"]
# добірка каналу → тема (перший збіг за початком назви добірки, без лапок і дужок)
BY_PLAYLIST = [("псалми", "Святе Письмо"), ("біблійна школа", "Святе Письмо"), ("журнал слово", "Святе Письмо"),
               ("благословення", "Слово і благословення на день"), ("днесь", "Слово і благословення на день"),
               ("сьома тайна", "Подружжя і сім'я"), ("жінки благодаті", "Подружжя і сім'я"),
               ("видавництво", "Книжки і видавництво"), ("реклама", "Книжки і видавництво"), ("ангел (", "Книжки і видавництво"),
               ("пісні", "Музика і фільми"), ("фільми", "Музика і фільми"), ("ангел нашої вулиці", "Музика і фільми"),
               ("новини", "Новини"), ("про нас", "Новини")]
# коли добірки немає — за словами в назві відео
BY_TITLE = [(r"літургі|утрен|вечірн|молебень|вервиц|акафіст|хресна дорога|панахид|трансляці|наживо", "Богослужіння"),
            (r"псалом|євангелі|біблі|святе письмо", "Святе Письмо"),
            (r"благословення|слово на день", "Слово і благословення на день"),
            (r"подружж|сім['’]|родин|шлюб|дітей|діти", "Подружжя і сім'я"),
            (r"колядк|пісня|концерт|хор |фільм", "Музика і фільми"),
            (r"новини|привітання|звернення|послання", "Новини")]


def flat(url, limit=None, lang=None):
    """lang="uk" дає назви мовою оригіналу замість автоперекладу, але тоді YouTube не віддає дат."""
    cmd = ["yt-dlp", "--flat-playlist", "-J", "--extractor-args", "youtubetab:approximate_date"]
    if lang:
        cmd += ["--extractor-args", "youtube:lang=" + lang]
    if limit:
        cmd += ["--playlist-end", str(limit)]
    r = subprocess.run(cmd + [url], capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-300:])
    return [e for e in json.loads(r.stdout)["entries"] if e and e.get("title") and e["title"] not in HIDDEN]


def norm(s):
    return re.sub(r'^[\s\[\]"“”«»]+', "", s).lower()


def topic_of(title, playlist):
    if playlist:
        p = norm(playlist)
        for start, t in BY_PLAYLIST:
            if p.startswith(start):
                return t
    for rx, t in BY_TITLE:
        if re.search(rx, title.lower()):
            return t
    return OTHER


def channel_videos(src):
    base = src["video"].rstrip("/")
    in_list = {}
    if src.get("video_playlists"):
        for p in flat(base + "/playlists"):
            for e in flat("https://www.youtube.com/playlist?list=" + p["id"]):
                in_list.setdefault(e["id"], p["title"])
    out, limit = [], src.get("video_limit", PER_CHANNEL)
    uk = {e["id"]: e["title"] for e in flat(base + "/videos", limit, "uk")}
    for e in flat(base + "/videos", limit):
        e["title"] = uk.get(e["id"], e["title"])
        ts = e.get("timestamp")
        if not ts:
            continue
        pl = in_list.get(e["id"], "")
        out.append({"id": e["id"], "t": e["title"].strip(), "d": datetime.date.fromtimestamp(ts).isoformat()[:7],
                    "ch": src["id"], "topic": topic_of(e["title"], pl), "pl": norm(pl).strip('"”» ]').capitalize() if pl else ""})
    return out


def main():
    srcs = [s for s in json.loads((ROOT / "data" / "sources.json").read_text(encoding="utf-8"))["sources"] if s.get("video")]
    f = ROOT / "data" / "videos.json"
    old = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"videos": []}
    videos, failed = [], []
    for s in srcs:
        try:
            got = channel_videos(s)
            if not got:
                raise RuntimeError("порожня відповідь")
            print(f"{len(got):4d}  {s['name']}")
        except Exception as ex:  # мережа або зміна YouTube: лишаємо, що було
            got = [v for v in old["videos"] if v["ch"] == s["id"]]
            failed.append(s["name"])
            print(f"НЕ ОНОВЛЕНО ({str(ex)[:80]}), лишилось старих {len(got)}: {s['name']}", file=sys.stderr)
        videos += got
    videos.sort(key=lambda v: v["d"], reverse=True)
    data = {"updated": datetime.date.today().isoformat(), "topics": TOPICS,
            "channels": {s["id"]: s["name"].split(",")[0].split(":")[0] for s in srcs}, "videos": videos}
    f.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    page = ROOT / "index.html"
    html = page.read_text(encoding="utf-8")
    block = "/*VIDEOS*/const VID=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";/*END VIDEOS*/"
    new, n = re.subn(r"/\*VIDEOS\*/.*?/\*END VIDEOS\*/", lambda m: block, html, flags=re.S)
    if n != 1:
        print("У index.html немає міток VIDEOS — сторінку не змінено.", file=sys.stderr)
        return 1
    page.write_text(new, encoding="utf-8")
    print(f"Відео: {len(videos)}; не оновлено каналів: {len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
