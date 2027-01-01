// Збирає товари зі shop.apostol.ua для дзеркального магазину (magazyn/).
// Запуск:  node tools/magazyn.js <тека> products   зібрати сторінки товарів (≈25 хв, робить паузи, щоб не навантажувати крамницю)
//          node tools/magazyn.js <тека> themes     зібрати, які товари в яких темах
//          python3 tools/magazyn_photos.py <тека>     підготувати обкладинки в img/shop/ (після products)
//          node tools/magazyn.js <тека> build      зробити data/shop/catalog.json і data/shop/info/*.json
// Потрібен Playwright: крамниця віддає сторінки лише справжньому браузеру. Нічого в крамниці не змінює.
const fs = require('fs'), path = require('path');
const [dir, mode] = process.argv.slice(2), SHOP = 'https://shop.apostol.ua/', OUT = path.join(__dirname, '../data/shop/');
if (!dir || !['products', 'themes', 'build'].includes(mode)) { console.error('node tools/magazyn.js <тека> products|themes|build'); process.exit(1); }
// Фото товару, які в новому магазині не показуємо (номер у галереї крамниці, рахунок від 0). Рішення Івана 01.01.2027: друге фото деформоване.
const HIDE = { '40-korotkikh-zupinok-dlya-krashchoi-versii-sebe': [1] };
const read = f => fs.readFileSync(path.join(dir, f), 'utf8').trim().split('\n').map(l => JSON.parse(l));
// Теми на сторінці магазину: сторінка крамниці → напис.
const THEMES = { 'novinki': 'Новинки', 'khiti-prodazhiv': 'Хіти', 'dlya-zhinok': 'Для жінок', 'dlya-simi': 'Для сім’ї', 'dityacha-literatura-vidavnitstva-apostol-naykrashchiy-podarunok-vid-mikolaya': 'Дітям', 'molitovniki': 'Молитовники', 'molytovni-nabory-do-deviatnyts-pompeiska-deviatnytsia-do-bohorodytsi-shcho-rozviazuie-vuzly-ta-do-sviatykh': 'Дев’ятниці', 'pro-mariu': 'Про Марію', 'dukhovnist': 'Духовність', 'knigi-na-velikiy-pist': 'На Великий піст', 'knyhy-ottsia-i-pro-ottsia-dolindo-ruotolo': 'Долиндо Руотоло', 'broshuri': 'Брошури' };

function parse(u) { // виконується в браузері, на сторінці крамниці
  return fetch(u).then(async x => {
    const t = await x.text();
    if (x.status === 429 || (t.length < 2000 && /challenge_passed/.test(t))) return { retry: x.status };
    if (x.status !== 200) return { u, status: x.status };
    const d = new DOMParser().parseFromString(t, 'text/html'); d.querySelectorAll('script,style').forEach(e => e.remove());
    const tx = e => e ? e.textContent.replace(/\s+/g, ' ').trim() : '', q = s => d.querySelector('main ' + s), at = (e, a) => e ? e.getAttribute(a) : '';
    const f = {}; d.querySelectorAll('.product-features__row').forEach(r => { const a = r.querySelector('th'), b = r.querySelector('td'); if (a && b) f[tx(a)] = tx(b); });
    const de = q('.product-description,main [data-view-block*="description"],main [itemprop=description]');
    return { u, t: tx(d.querySelector('h1')), sku: at(q('[itemprop=sku][content]'), 'content'), price: +at(q('[itemprop=price][content]'), 'content') || 0,
      old: parseFloat(tx(q('.product-price__old-price')).replace(/\s/g, '')) || 0, st: tx(d.querySelector('.product-header__availability')),
      cat: [...d.querySelectorAll('main .breadcrumbs a')].slice(2, 3).map(a => [tx(a), at(a, 'href')])[0] || [],
      pdf: at(q('iframe[src*="drive.google.com/file/"]'), 'src') || '', // уривок «зазирнути всередину»
      imgs: [...new Set([...d.querySelectorAll('main .gallery__photo-img')].map(i => at(i, 'src') || at(i, 'data-src')))].slice(0, 8), f,
      desc: de ? [...de.querySelectorAll('p,li,h2,h3,h4')].filter(e => !e.querySelector('p,li')).map(tx).filter(Boolean).join('\n') || tx(de) : '' };
  });
}

function parseTheme(u) { // те саме для відкритої сторінки теми: її наступні сторінки крамниця віддає лише звичайним переходом
  const cards = [...document.querySelectorAll('.catalogCard-title a,a.catalogCard-title')].map(a => a.href);
  if (!cards.length) return { retry: 'немає товарів' };
  return { u, cards, pages: Math.max(1, ...[...document.querySelectorAll('a[href*="page="]')].map(a => +(a.getAttribute('href').match(/page=(\d+)/) || [])[1] || 1)) };
}

async function collect() {
  const { chromium } = require('playwright'), b = await chromium.launch(), p = await (await b.newContext({ locale: 'uk-UA' })).newPage();
  const warm = async () => { await p.goto(SHOP, { waitUntil: 'load' }); await p.waitForTimeout(2500); await p.goto(SHOP + 'o-nas/'); };
  await warm();
  const get = async u => {
    let why;
    for (let k = 0; k < 5; k++) {
      const r = await (mode === 'themes' ? p.goto(u).then(() => p.evaluate(parseTheme, u)) : p.evaluate(parse, u)).catch(e => ({ retry: String(e) }));
      await p.waitForTimeout(2000); // Crawl-delay з robots.txt крамниці
      if (!r.retry) return r;
      why = r.retry; console.error('повтор', u, why); await p.waitForTimeout(5000 * (k + 1)); await warm();
    }
    throw new Error('не вдалося прочитати ' + u + ': ' + why);
  };
  const out = [], file = path.join(dir, mode + '.jsonl');
  if (mode === 'products') {
    const xml = await p.evaluate(u => fetch(u).then(r => { if (!r.ok) throw new Error('карта сайту ' + r.status); return r.text(); }), SHOP + 'content/export/shop.apostol.ua/catalog-sitemap.xml');
    for (const m of xml.matchAll(/<loc>([^<]+)/g)) out.push(await get(m[1]));
  } else for (const slug of Object.keys(THEMES)) {
    const u = SHOP + slug + '/', r = await get(u); if (!r.cards) throw new Error('немає сторінки теми ' + u);
    for (let i = 2; i <= r.pages; i++) r.cards.push(...(await get(u + 'filter/page=' + i + '/')).cards);
    out.push({ slug, n: r.cards.length, cards: [...new Set(r.cards)] });
  }
  fs.writeFileSync(file, out.map(x => JSON.stringify(x)).join('\n') + '\n'); await b.close(); console.log(file, out.length);
}

function build() {
  const slug = u => u.replace(SHOP, '').replace(/\/$/, ''), themes = read('themes.jsonl'), inTheme = {};
  for (const t of themes) for (const u of t.cards) (inTheme[slug(u)] ||= []).push(THEMES[t.slug]);
  const cats = [], info = {}, bad = [], look = Object.fromEntries(read('photos.jsonl').map(x => [x.u, x]));
  const items = read('products.jsonl').flatMap(x => {
    const u = slug(x.u);
    if (x.status) { bad.push(u + ': сторінка ' + x.status); return []; }
    if (!x.t || !x.price || !x.imgs.length || !x.cat[0]) { bad.push(u + ': бракує назви, ціни, фото або розділу'); return []; }
    if (!cats.includes(x.cat[0])) cats.push(x.cat[0]);
    const l = look[x.u]; if (!l) { bad.push(u + ': обкладинку не підготовлено'); return []; }
    const k = (parseInt(require('crypto').createHash('md5').update(u).digest('hex').slice(0, 2), 16) % 32).toString(), pic = i => i.replace(/^(https:\/\/shop\.apostol\.ua)?\/content\/images\//, ''), imgs = x.imgs.map(pic).filter((_, i) => !(HIDE[u] || []).includes(i)); imgs[0] = '/img/shop/' + l.file; // перше фото своє, підготовлене; решта з крамниці
    const { 'Автор': a1, 'Автор і упорядник': a2, 'Упорядник': a3, 'Видавець': v } = x.f, a = a1 || a2 || a3;
    (info[k] ||= {})[u] = { d: x.desc.split('\n').filter(Boolean), f: x.f, i: imgs };
    if (x.pdf) { if (/^https:\/\/drive\.google\.com\/file\/d\/[\w-]+\/preview$/.test(x.pdf)) info[k][u].pdf = x.pdf; else bad.push(u + ': дивна адреса уривка ' + x.pdf); }
    const b = { u, t: x.t, p: x.price, c: cats.indexOf(x.cat[0]) + 1, h: inTheme[u] || [], i: imgs[0], k };
    if (a) b.a = a; if (v) b.v = v.replace(/"/g, ''); if (x.old > x.price) b.o = x.old;
    if (x.st !== 'В наявності') b.s = x.st === 'Очікується' ? 2 : 1;
    if (l.ph) b.ph = 1;
    return [b];
  });
  const rank = b => (b.h.includes('Хіти') ? 0 : b.h.includes('Новинки') ? 1 : 2);
  items.sort((a, b) => rank(a) - rank(b));
  fs.rmSync(OUT + 'info', { recursive: true, force: true }); fs.mkdirSync(OUT + 'info', { recursive: true });
  const used = Object.values(THEMES).filter(t => items.some(b => !b.s && b.h.includes(t)));
  fs.writeFileSync(OUT + 'catalog.json', JSON.stringify({ made: new Date().toISOString().slice(0, 10), cats, themes: used, items }));
  for (const k in info) fs.writeFileSync(OUT + 'info/' + k + '.json', JSON.stringify(info[k]));
  console.log('товарів', items.length, 'у наявності', items.filter(b => !b.s).length, 'зі знижкою', items.filter(b => b.o).length, 'з уривком', Object.values(info).flatMap(Object.values).filter(d => d.pdf).length, cats, used); if (bad.length) console.log('НЕ ввійшли:\n' + bad.join('\n'));
}
(mode === 'build' ? Promise.resolve().then(build) : collect()).catch(e => { console.error(e); process.exit(1); });
