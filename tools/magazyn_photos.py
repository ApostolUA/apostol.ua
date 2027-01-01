"""Готує обкладинки для магазину (magazyn/): завантажує перше фото кожного товару зі shop.apostol.ua,
вирізає книжку там, де фото зняте на білому, сірому чи кольоровому тлі, обрізає порожні поля і кладе в img/shop/.

Запуск (після `node tools/magazyn.js <тека> products`):  python3 tools/magazyn_photos.py <тека> [тека з обкладинками видавництва]
Потрібно: pip install rembg onnxruntime pillow scikit-image.  Повторний запуск доробляє лише те, чого бракує.
Результат: img/shop/<товар>.webp і <тека>/photos.jsonl (його читає `magazyn.js build`).
"""
import json, os, re, subprocess, sys, time
import numpy as np
from PIL import Image

DIR = sys.argv[1]
SRC = sys.argv[2] if len(sys.argv) > 2 else None   # тека з готовими прозорими обкладинками видавництва (див. magazyn_covers.json)
COVERS = json.load(open(os.path.join(os.path.dirname(__file__), 'magazyn_covers.json')))
OUT = os.path.join(os.path.dirname(__file__), '..', 'img', 'shop')
SHOP = 'https://shop.apostol.ua'
AS_IS = re.compile('Листівки|Образки')      # пласкі картки: стоять на поличці як є
STAND = re.compile('Книги видавництва Апостол|Книги інших видавництв|Молитовники')   # книжки, які ставимо під один кут, коли є пласка обкладинка
PHOTO = re.compile('Вервиці')               # вервиці лишаються фотографією на всю плитку
KEEP = {'zibrannya-povchan-svyatiy-yoan-zolotoustiy.-tom-1', 'zibrannya-povchan-svyatiy-yoan-zolotoustiy-tom-2', 'deviatnytsia-do-sviatykh-podruhiv-lui-ta-zeli-marteniv-batkiv-sviatoi-terezy-vid-dytiatka-isusa-za-shchaslyve-odruzhenniai-simiu', 'bibliya-vesilna-10759-podarunkova.-u-den-vashogo-vinchannya', 'bibliya-dityacha-3049-bibliyni-labirinti-dlya-ditey', 'shliakh-do-myru-sertsia.-fulton-dzh.-shin'}                                # товари, де вирізання дало погану книжку (переглянуто очима): фото лишається як є
HULL = {'chista-lubov', 'natisnuti-na-pauzu.-100-mitey-tishi-dlya-mam-yaki-khochut-zustrichatisya-z-isusom'}   # білі книжки на білому тлі, де форму книжки дає опукла обводка всього надрукованого (переглянуто очима)
SCENE = {'sviate-pysmo-podarunkove-10265-04-pereklad-i.-khomenka-vinchalna',
         'bibliia-vesilna-10155-03-podarunkova-per.ohiienka',
         'bibliya-dityacha-3054-rozmalovka-osnovi-biblii',
         'deviatnytsiavervytsia-molytvy-do-yudy-tadeiaobrazok-z-molytvoiuvervychka-z-kryshtaliu-skla-8mm',
         'dityachi-biblii-dityachi-knigi_939',
         'blahodati-povna.-zhinky-i-zhyttia-v-povnoti-komplekt-knyha-i-robochyi-zoshyt',
         'deviatnytsia-do-bohorodytsi-shcho-rozviazuie-vuzly-vervychka.-molytovnyi-nabir.',
         'deviatnytsiavervytsia-molytvy-do-yudy-tadeiaobrazok-z-molytvoiuvervychka-z-naturalnoho-kaminnia-do-yudy-tadeia',
         'bibliya-dityacha-noiv-kovcheg-3052-istorii-dlya-malyat',
         'bibliia-per.ohiienka10155-51-indeksy',
         'bibliia-vesilna-10565-05-podarunkova-suchasnyi-pereklad',
         'sviate-pysmo-indeksy-10265-08-pereklad-i.-khomenka-bila',
         'tsinuy-kozhnu-mit.-zapisnik-dlya-tebe-nedatovaniy',
         'deviatnytsiavervytsia-molytvy-do-yudy-tadeiaobrazok-z-molytvoiuvervychka-z-kryshtaliu-8mm-z-triinychkom-sviatoho-yudy-tadeia'}   # знімки-сцени (комплекти, книжка на тканині): як і вервиці, лишаються фотографією на всю плитку
CUTOUTS = os.path.join(os.path.dirname(__file__), 'magazyn_cutouts')
os.makedirs(OUT, exist_ok=True); os.makedirs(os.path.join(DIR, 'raw'), exist_ok=True)


def download(x, name):
    f = os.path.join(DIR, 'raw', name)
    if os.path.exists(f) and os.path.getsize(f) > 500: return f
    u = SHOP + re.sub(r'/\d+x\d+l\d+mc0/', '/640x640l80mc0/', x['imgs'][0])
    for k in range(4):
        code = subprocess.run(['curl', '-s', '-o', f, '-w', '%{http_code}', '--max-time', '30', u], capture_output=True, text=True).stdout
        if code == '200': time.sleep(0.12); return f
        time.sleep(4 * (k + 1))
    raise SystemExit(f'не вдалося завантажити фото {u}: {code}')


def filled(im):
    """Маска пікселів, де щось є: не прозоро і не майже біле."""
    a = np.asarray(im.convert('RGBA')).astype(int)
    return (a[..., 3] > 16) & ~((a[..., 0] > 243) & (a[..., 1] > 243) & (a[..., 2] > 243))


def clean(m):
    """Чи фон уже порожній: рамка у 2 пікселі майже вся біла або прозора."""
    edge = np.concatenate([m[:2].ravel(), m[-2:].ravel(), m[:, :2].ravel(), m[:, -2:].ravel()])
    return edge.mean() < 0.1


def white_edge(im):
    """Чи по краях кадру біле тло (тоді це не пласка обкладинка на весь кадр, а знімок чи макет на білому)."""
    a = np.asarray(im.convert('RGB')).astype(int)
    edge = np.concatenate([a[:2].reshape(-1, 3), a[-2:].reshape(-1, 3), a[:, :2].reshape(-1, 3), a[:, -2:].reshape(-1, 3)])
    return (edge.min(1) > 243).mean() > 0.25


def strip_bars(im):
    """Зрізає чорні й білі смуги по краях (ними крамниця добиває фото до потрібної форми)."""
    a = np.asarray(im.convert('RGB')).astype(int)
    bar = lambda line: ((line.max(1) < 22).mean() > 0.98) or ((line.min(1) > 243).mean() > 0.98)
    t, b, l, rr = 0, a.shape[0], 0, a.shape[1]
    while b - t > 20 and bar(a[t]): t += 1
    while b - t > 20 and bar(a[b - 1]): b -= 1
    while rr - l > 20 and bar(a[t:b, l]): l += 1
    while rr - l > 20 and bar(a[t:b, rr - 1]): rr -= 1
    return im.crop((l, t, rr, b))


def studio(im):
    """Чи це знімок книжки на світлому нейтральному тлі (білому, сірому, бежевому). Пласку обкладинку на весь кадр вирізати не можна: модель вигризає малюнок."""
    a = np.asarray(im.convert('RGB')).astype(int)
    edge = np.concatenate([a[:3].reshape(-1, 3), a[-3:].reshape(-1, 3), a[:, :3].reshape(-1, 3), a[:, -3:].reshape(-1, 3)])
    return ((edge.min(1) >= 120) & (edge.max(1) - edge.min(1) <= 45)).mean() > 0.85


_sessions = {}
def book(im, is_hull=False):
    """Прибирає фон навколо книжки. Повертає None, якщо чисто не виходить: краще лишити фото як є, ніж показати обгризену книжку.
    Колір тут не рятує (біла обкладинка на білому тлі така сама, як тло), тому шукаємо форму книжки."""
    from rembg import remove, new_session
    from skimage.morphology import convex_hull_image, disk, remove_small_objects
    from skimage.measure import label
    from scipy import ndimage as nd
    rgb = im.convert('RGB'); a = np.asarray(rgb).astype(float)
    edge = np.concatenate([a[:2].reshape(-1, 3), a[-2:].reshape(-1, 3), a[:, :2].reshape(-1, 3), a[:, -2:].reshape(-1, 3)])
    white = (edge.min(1) > 243).mean() > 0.25                      # тло біле, а не сіре чи кольорове
    if not white and not studio(im): return None                    # пласка обкладинка на весь кадр: вирізати нічого
    solid = lambda m: m.sum() / max(1, convex_hull_image(m).sum())
    c = remove_small_objects(filled(rgb), max_size=max(20, a.shape[0] * a.shape[1] // 2000))
    if c.sum() < 50: return None
    hard = lambda m: Image.fromarray(np.dstack([a, nd.gaussian_filter(m.astype(float), 0.7) * 255]).astype('uint8'), 'RGBA')
    if white:                                                       # 1) усе небіле вкладається в опуклу фігуру без білих клинів: це і є книжка
        hull = convex_hull_image(c)
        inside = nd.binary_fill_holes(nd.binary_closing(np.pad(c, 8), disk(6)))[8:-8, 8:-8]
        if is_hull or (hull & ~inside).sum() / hull.sum() < 0.025: return hard(hull)
    for model in (('u2net', 'isnet-general-use') if white else ('isnet-general-use', 'u2net')):   # 2) модель, якщо вийшла одна суцільна фігура
        s = _sessions.get(model) or _sessions.setdefault(model, new_session(model))
        cut = remove(rgb, session=s, post_process_mask=True)
        m = np.asarray(cut)[..., 3] > 128
        if m.mean() < 0.12: continue
        parts = label(m); biggest = np.bincount(parts[m]).max() / m.sum()
        if biggest > 0.97 and solid(m) > 0.9 and (not white or (m & c).sum() / c.sum() > 0.85):
            return cut
    if not white: return None
    ys, xs = np.where(c)
    if (np.ptp(xs) + 1) / a.shape[1] > 0.93 and (np.ptp(ys) + 1) / a.shape[0] > 0.93: return None   # пласка світла обкладинка на весь кадр
    # 3) Світле, що тягнеться від країв кадру, стає прозорим рівно настільки, наскільки воно схоже на тло: так зникає фон,
    # а м'яка тінь зі знімка лишається тінню. Біле всередині обкладинки не зачіпається. Лише коли книжка лишилась цілою фігурою.
    tone = np.median(edge[edge.min(1) > 225], 0) - 4
    parts = label(a.min(2) >= 225)
    out = np.unique(np.concatenate([parts[0], parts[-1], parts[:, 0], parts[:, -1]]))
    back = nd.binary_dilation(np.isin(parts, out[out > 0]), disk(1))
    alpha = np.where(back, np.clip(((tone - a) / tone).max(2), 0, 1), 1.0)
    m = nd.binary_opening(alpha > 0.5, disk(3))
    if m.sum() < 50 or solid(m) < 0.9 or np.bincount(label(m)[m]).max() / m.sum() < 0.97:
        # 4) Знімок на світлому тлі з густою тінню: тло разом із тінню прибираємо начисто, якщо книжка лишається цілою фігурою.
        parts = label(a.min(2) >= tone.min() - 38)
        out = np.unique(np.concatenate([parts[0], parts[-1], parts[:, 0], parts[:, -1]]))
        parts = label(nd.binary_opening(~np.isin(parts, out[out > 0]), disk(4)))
        if parts.max() == 0: return None
        m = nd.binary_fill_holes(parts == np.bincount(parts[parts > 0]).argmax())
        return hard(m) if m.mean() > 0.12 and solid(m) > 0.93 else None
    color = np.clip((a - (1 - alpha[..., None]) * (tone + 4)) / np.maximum(alpha[..., None], 0.02), 0, 255)
    return Image.fromarray(np.dstack([color, alpha * 255]).astype('uint8'), 'RGBA')


def defringe(im):
    """Знімає з краю вирізаної книжки смужку у 2 точки: там лишається світлий обідок від старого тла."""
    from PIL import ImageFilter
    r, g, b, a = im.split()
    return Image.merge('RGBA', (r, g, b, a.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(0.6))))


def stand(cover, hard, pages, H=640, yaw=28):
    """Пласка обкладинка -> книжка, що стоїть. Кут і висота в усіх однакові; малюнок не змінюється, міняється лише перспектива.
    Тверда обкладинка має товстий корінець, м'яка тонший (за кількістю сторінок), книжечка на скобі лише згин."""
    from PIL import ImageDraw, ImageFilter, ImageChops
    c = cover.convert('RGB'); a = np.asarray(c).min(2)
    if a[:, :3].mean() < 245 and a[:, -3:].mean() < 245:                                             # білі поля лише згори і знизу: це поля картинки, а не обкладинка
        rows = np.where(a.min(1) < 250)[0]; c = c.crop((0, rows[0], c.size[0], rows[-1] + 1))
    W = round(H * c.size[0] / c.size[1]); c = c.resize((W, H), Image.LANCZOS)
    staple = not hard and pages <= 64
    T = H * (0.012 if staple else min(0.075, 0.016 + pages * 0.0001 + (0.008 if hard else 0)))     # товщина книжки
    t, d = np.radians(yaw), 1e6 * H                                                                  # кут повороту і відстань камери
    P = lambda x, y, z: (x * d / (d + z), (y - H * 0.45) * d / (d + z) + H * 0.45)
    x = np.arange(W)[None, :, None]
    if hard:                                                                                         # широкий м'який згин уздовж корінця: світлий відблиск і ледь помітна тінь за ним
        g0, gw = H * 0.03, H * 0.009
        k = 1 + 0.13 * np.exp(-((x - g0) / gw) ** 2) - 0.14 * np.exp(-((x - g0 - 1.7 * gw) / (0.55 * gw)) ** 2)
    elif not staple: k = 1 - 0.10 * np.exp(-((x - H * 0.024) / (H * 0.0022)) ** 2)                   # м'яка на клеї: тонка лінія біговки
    else: k = np.ones((1, W, 1))
    c = Image.fromarray(np.clip(np.asarray(c, float) * k, 0, 255).astype('uint8'))
    L = lambda u, w, y: P(u * np.cos(t) - w * np.sin(t), y - w * 0.32, u * np.sin(t) + w * np.cos(t))   # y - w*0.32: дивимось трохи згори, видно верхній обріз           # точка книжки (u вздовж обкладинки, w углиб) на знімку
    bulge, n = (T * 0.3, 24) if hard else (0, 1)                                                      # тверда має заокруглений корінець, м'яка майже плаский
    arc = [(-bulge * np.sin(a), T / 2 * (1 - np.cos(a)), a) for a in np.linspace(0, np.pi, n + 1)]
    F = [L(0, 0, 0), L(W, 0, 0), L(W, 0, H), L(0, 0, H)]
    pts = F + [L(u, w, y) for u, w, _ in arc for y in (0, H)] + [L(W, T * 2.6, 0)]
    ox, oy = 2 - min(q[0] for q in pts), 2 - min(q[1] for q in pts)
    size = (int(max(q[0] for q in pts) + ox + 2), int(max(q[1] for q in pts) + oy + 2))
    sh = lambda quad: [(x + ox, y + oy) for x, y in quad]
    out = Image.new('RGBA', size, (0, 0, 0, 0))

    def put(img, quad, grow=0):
        w, h = img.size; pad = Image.fromarray(np.pad(np.asarray(img.convert('RGB')), ((2, 2), (2, 2), (0, 0)), mode='edge'))   # краї повторено, щоб при натягуванні не темніли
        src = [(2, 2), (w + 2, 2), (w + 2, h + 2), (2, h + 2)]; A = []
        for (x, y), (u, v) in zip(quad, src):
            A += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        k = np.linalg.solve(np.array(A, float), np.array(src, float).reshape(8))
        layer = pad.convert('RGBA').transform(size, Image.PERSPECTIVE, list(k), Image.BICUBIC)
        m = Image.new('L', (size[0] * 3, size[1] * 3), 0); ImageDraw.Draw(m).polygon([(x * 3, y * 3) for x, y in quad], fill=255, outline=255, width=grow)
        layer.putalpha(m.resize(size, Image.LANCZOS)); out.alpha_composite(layer)
    # Корінця на фото нема: малюнок переходить на нього дзеркально від лівого краю обкладинки, чітко, без розмиття.
    pt = lambda a: (-bulge * np.sin(a), T / 2 * (1 - np.cos(a)))
    seg = [np.hypot(arc[i + 1][0] - arc[i][0], arc[i + 1][1] - arc[i][1]) for i in range(n)]; pos = np.concatenate([[0], np.cumsum(seg)])
    for i in reversed(range(n)):
        a0, a1 = max(0, arc[i][2] - 0.06), min(np.pi, arc[i + 1][2] + 0.06)                          # смужки трохи заходять одна на одну, щоб не було швів
        (u0, w0), (u1, w1) = pt(a0), pt(a1); mid = (a0 + a1) / 2 / np.pi
        dark = 0.03 + 0.30 * mid ** 0.9                  # що далі від лицьової сторони, то темніше
        if hard: strip = Image.blend(c.crop((int(pos[i]), 0, int(pos[i]) + max(1, int(np.ceil(seg[i]))), H)).transpose(Image.FLIP_LEFT_RIGHT), Image.new('RGB', (max(1, int(np.ceil(seg[i]))), H), (0, 0, 0)), dark)
        else:                                                                                        # м'яка на клеї й на скобі: плаский корінець кольору лівого краю, різкі кути
            strip = c.crop((0, 0, max(2, W // 60), H)).resize((max(8, int(T)), H)).filter(ImageFilter.GaussianBlur(3))
            strip = Image.blend(strip, Image.new('RGB', strip.size, (0, 0, 0)), 0.10 if staple else 0.16)
        put(strip, sh([L(u1, w1, 0), L(u0, w0, 0), L(u0, w0, H), L(u1, w1, H)]), 5)
    put(c, sh(F))
    top = Image.new('RGBA', (size[0] * 3, size[1] * 3), (0, 0, 0, 0)); g = ImageDraw.Draw(top)       # верхній обріз: сторінки, у твердої ще й краї палітурки
    s3 = lambda q: [(x * 3, y * 3) for x, y in sh(q)]
    edge = tuple(int(v * 0.8) for v in np.asarray(c.crop((0, 0, W, 3))).reshape(-1, 3).mean(0))
    if staple: g.polygon(s3([L(0, 0, 0), L(W, 0, 0), L(W, T * 2.6, 0), L(0, T * 0.5, 0)]), fill=(246, 245, 240, 255))   # книжечка на скобі: сторінки вгорі трохи розкриті віялом
    else: g.polygon(s3([L(0, 0, 0), L(W, 0, 0), L(W, T, 0)] + [L(u, w, 0) for u, w, _ in reversed(arc)]), fill=edge + (255,) if hard else (244, 242, 236, 255))
    if hard: b, i = T * 0.13, H * 0.012; g.polygon(s3([L(i, b, 0), L(W - i, b, 0), L(W - i, T - b, 0), L(i, T - b, 0)]), fill=(244, 242, 236, 255))
    out.alpha_composite(top.resize(size, Image.LANCZOS))
    if hard:                                                                                         # у твердої палітурки кути трохи заокруглені
        al = out.split()[3]; r = H * 0.006
        soft = al.filter(ImageFilter.GaussianBlur(r)).point(lambda v: 255 if v > 150 else 0).filter(ImageFilter.GaussianBlur(0.8))
        out.putalpha(ImageChops.multiply(al, soft))
    return out


def trim(im, m):
    rows, cols = np.where(m.mean(1) > 0.02)[0], np.where(m.mean(0) > 0.02)[0]
    if not len(rows) or not len(cols): return im
    return im.crop((cols[0], rows[0], cols[-1] + 1, rows[-1] + 1))


done = {}
log = os.path.join(DIR, 'photos.jsonl')
if os.path.exists(log): done = {r['u']: r for r in map(json.loads, open(log))}
with open(log, 'a') as out:
    for line in open(os.path.join(DIR, 'products.jsonl')):
        x = json.loads(line)
        if x['u'] in done or not x.get('imgs'): continue
        name = x['u'].replace(SHOP + '/', '').strip('/').replace('/', '_')
        im = Image.open(download(x, name)); im.load()
        m = filled(im); r = {'u': x['u'], 'file': name + '.webp'}
        if name in SCENE or PHOTO.search(x['cat'][0]) and not clean(m): r['ph'] = 1
        elif os.path.exists(os.path.join(CUTOUTS, r['file'])):      # фон прибрано окремо (Adobe «прибрати фон»): складні знімки на білому тлі з тінню
            im = Image.open(os.path.join(CUTOUTS, r['file'])); im.load(); im = trim(im, filled(im)); r['cut'] = True
            im.save(os.path.join(OUT, r['file']), 'WEBP', quality=84, method=4)
            out.write(json.dumps(r, ensure_ascii=False) + '\n'); out.flush(); continue
        elif name in COVERS:
            if not SRC and not os.path.exists(os.path.join(OUT, r['file'])): raise SystemExit(f'для {name} потрібна тека з обкладинками видавництва (другий аргумент)')
            if SRC:
                im = Image.open(os.path.join(SRC, COVERS[name])); im.load(); im = trim(im, filled(im)); im.thumbnail((640, 640))
                im.save(os.path.join(OUT, r['file']), 'WEBP', quality=84, method=4)
            r['own'] = 1; out.write(json.dumps(r, ensure_ascii=False) + '\n'); out.flush(); continue
        elif not AS_IS.search(x['cat'][0]) and name not in KEEP:
            im = strip_bars(im)
            c = book(im, name in HULL)
            r['cut'] = bool(c)
            if c: im = defringe(c)
            elif STAND.search(x['cat'][0]) and im.mode in ('RGB', 'L') and 1.15 < im.size[1] / im.size[0] < 1.9 and not white_edge(im):   # пласка обкладинка на весь кадр
                f = x.get('f', {}); pages = int(re.sub(r'\D', '', f.get('К-сть сторінок', '')) or 150)
                im = stand(im, f.get('Обкладинка', '').lower().startswith(('тверд', 'картон')), pages); r['std'] = 1
            m = filled(im)
        if not r.get('ph') and not r.get('std') and (clean(m) or r.get('cut')): im = trim(im, m)
        im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') else 'RGB').save(os.path.join(OUT, r['file']), 'WEBP', quality=84, method=4)
        out.write(json.dumps(r, ensure_ascii=False) + '\n'); out.flush()
print('готово')
