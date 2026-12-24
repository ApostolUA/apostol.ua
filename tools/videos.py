"""Розділ «Відео» на головній: збирає нові відео з каналів бази джерел.

Запуск: python3 tools/videos.py
Бере з data/sources.json джерела з позначкою "video" (адреса каналу YouTube),
через yt-dlp (без ключа) читає останні відео й добірки, визначає тему
і пише data/videos.json та список VIDEOS у index.html (між мітками VIDEOS).
Якщо YouTube не відповів для каналу — його старі відео лишаються як були.
Дати YouTube тут віддає приблизно («7 місяців тому»), тому на сайті показуємо місяць і рік.
"""
import concurrent.futures as cf
import datetime
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PER_CHANNEL = 300
INFO_PER_RUN = 300  # YouTube обмежує часті запити: описи й точні дати дотягуємо порціями, запуск за запуском
BIG_PLAYLIST = 200  # щоденні добірки на сотні відео цілком не беремо, лише їхні найновіші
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
            (r"колядк|пісня|концерт|хор |фільм|молитва прослави|вечір прослави|worship|official video|кліп", "Музика і фільми"),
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


def pl_name(pl):
    """Назва програми для фільтра: як у добірці на YouTube, лише щоденні добірки за місяцями й роками зведено в одну."""
    t = " ".join((pl or "").replace("\ufeff", "").split())
    low = t.lower()
    if low.startswith("днесь"):
        return "Днесь"
    if low.startswith("благословення"):
        return "Благословення на день"
    t = re.sub(r'"([^"]*)"', r"«\1»", t)
    bare = t.strip('[]“”«»" ')  # назва цілком у дужках чи лапках: [ «Жива віра» ] → Жива віра
    if bare and not re.search(r'[\[\]“”«»"]', bare):
        t = bare
    if t.isupper():
        t = t.capitalize()
    return t[:1].upper() + t[1:]


def row(e, src, pl, own):
    ts = e.get("timestamp")
    if not ts:
        return None
    v = {"id": e["id"], "t": e["title"].strip(), "d": datetime.date.fromtimestamp(ts).isoformat()[:7], "ch": src["id"],
         "dur": int(e["duration"]) if e.get("duration") else None,
         "topic": src.get("video_topic") or topic_of(e["title"], pl), "pl": pl_name(pl)}
    if re.search(r"знаки часу\D{0,12}\d", v["t"], re.I):  # випуск програми завжди в її добірці, хоч би де лежав на YouTube
        v["pl"] = "Знаки часу"
    by = e.get("channel") or ""
    if by and own and by != own:  # чуже відео в добірці каналу: показуємо справжнього автора
        v["by"], v["byu"] = by, e.get("channel_url") or ""
    return v


def channel_videos(src):
    """Усе береться зі списків каналу й добірок (кілька запитів на канал), без запиту на кожне відео."""
    base = src["video"].rstrip("/")
    in_list, extra = {}, {}
    if src.get("video_playlists"):
        for p in flat(base + "/playlists"):
            items = flat("https://www.youtube.com/playlist?list=" + p["id"])
            for e in items:
                in_list.setdefault(e["id"], p["title"])
                if len(items) < BIG_PLAYLIST:  # тематичну добірку (музика, фільми, курс) беремо всю
                    extra.setdefault(e["id"], e)
    names = [e.get("channel") for e in extra.values() if e.get("channel")]
    own = max(set(names), key=names.count) if names else ""
    out, limit = [], src.get("video_limit", PER_CHANNEL)
    uk = {e["id"]: e["title"] for e in flat(base + "/videos", limit, "uk")}
    for e in flat(base + "/videos", limit):
        e["title"] = uk.get(e["id"], e["title"])
        e.pop("channel", None)  # своє відео каналу
        extra.pop(e["id"], None)
        out.append(row(e, src, in_list.get(e["id"], ""), own))
    out += [row(e, src, in_list[e["id"]], own) for e in extra.values()]  # старіші й чужі відео з добірок
    return [v for v in out if v]


def shard(vid):
    """Ім'я файлу з описами: перша літера id; великі й малі літери розводимо, бо на Mac файли A.json і a.json — один файл."""
    c = vid[0]
    return ("u" + c.lower()) if c.isupper() else ("d" if c.isdigit() else "l") + (c if c.isalnum() else "x")


def info(vid):
    """Точна дата, тривалість і опис одного відео — те, що автор сам написав на YouTube."""
    r = subprocess.run(["yt-dlp", "--skip-download", "--no-warnings", "-J", "--extractor-args", "youtube:lang=uk",
                        "https://www.youtube.com/watch?v=" + vid], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        return vid, None
    j = json.loads(r.stdout)
    d = j.get("upload_date") or ""
    return vid, {"d": f"{d[:4]}-{d[4:6]}-{d[6:8]}" if len(d) == 8 else "", "dur": j.get("duration"),
                 "desc": (j.get("description") or "").strip()[:2500],
                 "t": (j.get("title") or "").strip(), "by": j.get("channel") or "", "byu": j.get("channel_url") or ""}


def add_info(videos):
    """Дописує точні дати й зберігає авторські описи (data/video_info/). Уже зібране не перечитує; нове — порціями."""
    f = ROOT / "tools" / "cache" / "video_info.json"  # повний запас, щоб не питати YouTube двічі
    f.parent.mkdir(exist_ok=True)
    cache = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    # спершу ті, що без дати (їх інакше не показати), далі найновіші
    todo = sorted((v for v in videos if v["id"] not in cache), key=lambda v: (bool(v["d"]), v["d"]), reverse=False)
    todo = [v["id"] for v in todo if not v["d"]] + [v["id"] for v in sorted((x for x in todo if x["d"]), key=lambda x: x["d"], reverse=True)]
    per_run = 0 if "--no-info" in sys.argv else INFO_PER_RUN  # --no-info: коли YouTube просить «підтвердити, що ви не бот»
    left, todo = max(0, len(todo) - per_run), todo[:per_run]
    miss = 0
    with cf.ThreadPoolExecutor(2) as ex:
        for vid, got in ex.map(info, todo):
            if got:
                cache[vid] = got
            else:
                miss += 1
    print(f"Запитів описів: {len(todo)}, без відповіді: {miss}, лишилось на наступні запуски: {left + miss}")
    keep = {v["id"] for v in videos}
    f.write_text(json.dumps(cache, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    # описи для сайту — дрібними файлами за першою літерою id: сторінка відео тягне лише свій
    out = ROOT / "data" / "video_info"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.json"):
        old.unlink()
    shards = {}
    for k in keep & set(cache):
        if cache[k].get("desc"):
            shards.setdefault(shard(k), {})[k] = cache[k]["desc"]
    for name, part in shards.items():
        (out / (name + ".json")).write_text(json.dumps(part, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for v in videos:
        got = cache.get(v["id"])
        if got and got["d"]:
            v["d"] = got["d"]
        if got and got.get("dur"):
            v["dur"] = got["dur"]
    print(f"Описів: {len(keep & set(cache))} з {len(videos)}")


def dedupe(videos):
    """Одне відео — один запис: те саме відео буває і на своєму каналі, і в чужій добірці. Лишаємо запис рідного каналу."""
    best = {}
    for v in videos:
        o = best.get(v["id"])
        if o is None or (o.get("by") and not v.get("by")):
            if o and o["pl"] and not v["pl"]:
                v["pl"], v["topic"] = o["pl"], o["topic"]
            best[v["id"]] = v
        elif v["pl"] and not o["pl"]:
            o["pl"], o["topic"] = v["pl"], v["topic"]
    return list(best.values())


def older(old, got, ch):
    """З чужих каналів беремо лише останні відео; давніші, які вже є на сайті, лишаємо — інакше нове щодня витісняло б старе."""
    ids, edge = {v["id"] for v in got}, min(v["d"] for v in got)[:7]
    return [v for v in old if v["ch"] == ch and v["id"] not in ids and v["d"][:7] <= edge]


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
            was = {v["id"] for v in old["videos"] if v["ch"] == s["id"]}
            limit = s.get("video_limit", PER_CHANNEL)
            if len({v["id"] for v in got}) < 0.8 * min(len(was), limit):  # YouTube віддав лише частину списку
                raise RuntimeError(f"прийшло {len(got)} замість {len(was)}")
            print(f"{len(got):4d}  {s['name']}")
            got += older(old["videos"], got, s["id"])
        except Exception as ex:  # мережа або зміна YouTube: лишаємо, що було
            got = [v for v in old["videos"] if v["ch"] == s["id"]]
            failed.append(s["name"])
            print(f"НЕ ОНОВЛЕНО ({str(ex)[:80]}), лишилось старих {len(got)}: {s['name']}", file=sys.stderr)
        videos += got
    videos[:] = dedupe(videos)
    add_info(videos)
    videos.sort(key=lambda v: v["d"], reverse=True)
    data = {"updated": datetime.date.today().isoformat(), "topics": TOPICS,
            "channels": {s["id"]: {"n": s["name"].split(",")[0].split(":")[0], "site": s["url"], "yt": s["video"]} for s in srcs},
            "videos": videos}
    f.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    page = ROOT / "index.html"
    html = page.read_text(encoding="utf-8")
    # у сторінці лишається тільки кількість; сам список (сотні кілобайт) сторінка дотягує окремо з data/videos.json
    stub = dict(data, videos=[], n=len(videos))
    block = "/*VIDEOS*/let VID=" + json.dumps(stub, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";/*END VIDEOS*/"
    new, n = re.subn(r"/\*VIDEOS\*/.*?/\*END VIDEOS\*/", lambda m: block, html, flags=re.S)
    if n != 1:
        print("У index.html немає міток VIDEOS — сторінку не змінено.", file=sys.stderr)
        return 1
    page.write_text(new, encoding="utf-8")
    print(f"Відео: {len(videos)}; не оновлено каналів: {len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
