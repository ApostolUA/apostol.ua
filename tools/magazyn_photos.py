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
PHOTO = re.compile('Вервиці')               # вервиці лишаються фотографією на всю плитку
KEEP = {'deviatnytsia-do-sviatykh-podruhiv-lui-ta-zeli-marteniv-batkiv-sviatoi-terezy-vid-dytiatka-isusa-za-shchaslyve-odruzhenniai-simiu', 'bibliya-vesilna-10759-podarunkova.-u-den-vashogo-vinchannya', 'bibliya-dityacha-3049-bibliyni-labirinti-dlya-ditey', 'shliakh-do-myru-sertsia.-fulton-dzh.-shin'}                                # товари, де вирізання дало погану книжку (переглянуто очима): фото лишається як є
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
            m = filled(im)
        if not r.get('ph') and (clean(m) or r.get('cut')): im = trim(im, m)
        im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') else 'RGB').save(os.path.join(OUT, r['file']), 'WEBP', quality=84, method=4)
        out.write(json.dumps(r, ensure_ascii=False) + '\n'); out.flush()
print('готово')
