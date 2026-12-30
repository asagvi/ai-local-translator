# Sitios reales con el LLM simulado: ida y vuelta, restos, errores de la página y cuánto se traduce.
import json, sys, time
from playwright.sync_api import sync_playwright
from lab import BROWSER, Lab, wait
SITES = '''https://en.wikipedia.org/wiki/Bicycle
https://github.com/facebook/react
https://github.com/facebook/react/issues
https://github.com/facebook/react/blob/main/packages/react/index.js
https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch
https://news.ycombinator.com/
https://www.bbc.com/news
https://react.dev/learn
https://docs.python.org/3/tutorial/classes.html
https://www.w3schools.com/tags/tag_code.asp
https://www.npmjs.com/package/express
https://stackoverflow.com/questions/231767/what-does-the-yield-keyword-do-in-python
https://old.reddit.com/r/programming/
https://www.youtube.com/watch?v=vx2u5uUu3DE
https://www.msn.com/en-us
https://www.amazon.com/dp/B08N5WRWNW
https://www.theguardian.com/international
https://vuejs.org/guide/introduction.html
https://arxiv.org/abs/1706.03762
https://lobste.rs/
https://www.ebay.com/b/Laptops/175672/bn_1648276
https://dev.to/
https://ar.wikipedia.org/wiki/%D8%AF%D8%B1%D8%A7%D8%AC%D8%A9
https://tailwindcss.com/docs/installation'''.split()
# Texto a la vista (también en shadow roots), sin código: letras en total y en mayúsculas (así devuelve el simulado).
SEEN = '''() => { let all = 0, up = 0, left = 0; const miss = []; const walk = (root) => { const w = document.createTreeWalker(root, 5); while (w.nextNode()) { const n = w.currentNode;
  if (n.nodeType === 1) { if (n.shadowRoot) walk(n.shadowRoot); continue; } const p = n.parentElement || root.host, v = n.nodeValue; if (/(^|\\s)ES:/.test(v)) left++;
  if (!p || !/\\p{L}{3}/u.test(v) || p.closest('script,style,noscript,template,code,pre,kbd,samp,svg,textarea,[translate=no],.notranslate')) continue;
  const r = document.createRange(); r.selectNodeContents(n); const b = r.getBoundingClientRect(); if (!b.width || b.bottom < 0 || b.top > innerHeight || b.right < 0 || b.left > innerWidth || !p.checkVisibility?.({ opacityProperty: true, visibilityProperty: true })) continue;
  const l = v.replace(/[^\\p{L}]/gu, '').length; all += l; if (v === v.toUpperCase()) up += l; else if (miss.length < 4) miss.push(v.trim().slice(0, 40)); } }; walk(document.body); return { all, up, left, miss }; }'''
# Uso: e2e_sites.py 1/3 (una parte) o e2e_sites.py guardian (los que tienen ese texto)
arg = sys.argv[1] if len(sys.argv) > 1 else '1/1'
part, total = map(int, arg.split('/')) if '/' in arg else (1, 1)
if '/' not in arg: SITES = [u for u in SITES if arg in u]
with sync_playwright() as p:
    lab = Lab(p); lab.settings(maxChars=6000, concurrency=4)
    for url in SITES[part - 1::total]:
        r = {'sitio': url.split('//')[1][:46], 'nav': BROWSER}; errs = []; pg = lab.ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:110]))
        try:
            resp = pg.goto(url, wait_until='domcontentloaded', timeout=15000); time.sleep(3); r['http'] = resp.status if resp else 0
            base, before = len(errs), pg.evaluate(SEEN); lab.mock.log.clear(); t0 = time.time(); lab.send(pg, 'translate')
            st = wait(lambda: (lambda s: s if not s['pending'] and not s['analyzing'] else None)(lab.send(pg, 'status')), 10) or lab.send(pg, 'status'); r['seg'] = round(time.time() - t0, 1)
            time.sleep(0.6); v = pg.evaluate(SEEN); r['%'] = round(100 * v['up'] / max(1, v['all'])); r['%antes'] = round(100 * before['up'] / max(1, before['all'])); r['faltan'] = v['miss'] if r['%'] < 90 else []
            n = len(lab.mock.asked('ES')); time.sleep(4); r['consultas'] = n; r['quieto+4s'] = len(lab.mock.asked('ES')) - n
            pg.mouse.move(600, 400); [(pg.mouse.wheel(0, 700), time.sleep(0.4)) for _ in range(3)]; time.sleep(1)
            st = lab.send(pg, 'status'); r['done'], r['err'] = st['done'], st['errors'] or st['error']; lab.send(pg, 'original'); time.sleep(0.5); r['restos'] = pg.evaluate(SEEN)['left'] - before['left']; r['errores nuevos'] = errs[base:][:2]
        except Exception as e: r['falló'] = str(e).split('\\n')[0][:140]
        print(json.dumps(r, ensure_ascii=False), flush=True); pg.close()
    lab.ctx.close()
