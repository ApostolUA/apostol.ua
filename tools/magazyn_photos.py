"""Готує обкладинки для магазину (magazyn/): завантажує перше фото кожного товару зі shop.apostol.ua,
вирізає книжку там, де фото зняте на сірому чи кольоровому тлі, обрізає порожні поля і кладе в img/shop/.

Запуск (після `node tools/magazyn.js <тека> products`):  python3 tools/magazyn_photos.py <тека>
Потрібно: pip install rembg onnxruntime pillow scikit-image.  Повторний запуск доробляє лише те, чого бракує.
Результат: img/shop/<товар>.webp і <тека>/photos.jsonl (його читає `magazyn.js build`).
"""
import json, os, re, subprocess, sys, time
import numpy as np
from PIL import Image

DIR = sys.argv[1]
OUT = os.path.join(os.path.dirname(__file__), '..', 'img', 'shop')
SHOP = 'https://shop.apostol.ua'
AS_IS = re.compile('Листівки|Образки')      # пласкі картки: стоять на поличці як є
PHOTO = re.compile('Вервиці')               # вервиці лишаються фотографією на всю плитку
KEEP = {'deviatnytsia-do-sviatykh-podruhiv-lui-ta-zeli-marteniv-batkiv-sviatoi-terezy-vid-dytiatka-isusa-za-shchaslyve-odruzhenniai-simiu', 'bibliya-vesilna-10759-podarunkova.-u-den-vashogo-vinchannya', 'bibliya-dityacha-3049-bibliyni-labirinti-dlya-ditey', 'shliakh-do-myru-sertsia.-fulton-dzh.-shin'}                                # товари, де вирізання дало погану книжку (переглянуто очима): фото лишається як є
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
def cut(im):
    """Вирізає книжку. Повертає None, якщо вийшла не суцільна фігура: краще лишити фото як є, ніж показати обгризену книжку."""
    from rembg import remove, new_session
    from skimage.morphology import convex_hull_image
    from skimage.measure import label
    for model in ('isnet-general-use', 'u2net'):
        s = _sessions.get(model) or _sessions.setdefault(model, new_session(model))
        c = remove(im.convert('RGB'), session=s, post_process_mask=True)
        m = np.asarray(c)[..., 3] > 128
        if m.mean() < 0.12: continue
        parts = label(m); biggest = np.bincount(parts[m]).max() / m.sum()
        if biggest > 0.97 and m.sum() / convex_hull_image(m).sum() > 0.9: return c
    return None


def clear_white(im):
    """Робить прозорим майже білий фон, що тягнеться від країв: інакше на поличці видно блідий прямокутник фотографії.
    Вищерблені краї білих обкладинок потім загладжує, щоб тінь від книжки була рівною."""
    from skimage.measure import label
    from skimage.morphology import disk
    from scipy import ndimage as nd
    a = np.asarray(im.convert('RGBA')).copy()
    parts = label((a[..., :3].min(2) >= 232) | (a[..., 3] < 16))
    edge = np.unique(np.concatenate([parts[0], parts[-1], parts[:, 0], parts[:, -1]]))
    book = np.pad(~np.isin(parts, edge[edge > 0]), 16)
    book = nd.binary_fill_holes(nd.binary_closing(book, disk(12)))[16:-16, 16:-16]
    a[..., 3] = np.minimum(a[..., 3], nd.gaussian_filter(book.astype(float), 0.7) * 255)
    return Image.fromarray(a)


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
        if not clean(m):
            if PHOTO.search(x['cat'][0]): r['ph'] = 1
            elif not AS_IS.search(x['cat'][0]):
                im = strip_bars(im); m = filled(im)
                c = cut(im) if studio(im) and name not in KEEP else None
                r['cut'] = bool(c)
                if c: im = c; m = filled(im)
        if not r.get('ph') and (clean(m) or r.get('cut')):
            if not r.get('cut'): im = clear_white(im)
            im = trim(im, m)
        im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') else 'RGB').save(os.path.join(OUT, r['file']), 'WEBP', quality=84, method=4)
        out.write(json.dumps(r, ensure_ascii=False) + '\n'); out.flush()
print('готово')
