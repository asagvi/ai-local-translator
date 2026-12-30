"""Laboratorio de pruebas: navegador real (AIT_BROWSER=chrome|brave|chromium), LLM simulado que puede retener o hacer
fallar respuestas, y ayudas para el popup, el indicador y la tarjeta (Shadow DOM closed, por CDP)."""
import json, os, re, sys, tempfile, threading, time, traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

EXT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BROWSER = os.environ.get('AIT_BROWSER', 'chromium')
EXE = {'chrome': '/usr/bin/google-chrome', 'brave': '/usr/bin/brave-browser'}.get(BROWSER)
TAG = re.compile(r'(</?g\d+>|<x\d+/>)')
MARK = {'Español': 'ES', 'Français': 'FR', 'English': 'EN', 'Deutsch': 'DE'}


class Mock:
    """Traduce a MAYÚSCULAS con el idioma delante (ES:, FR:…). hold(idioma, texto) retiene hasta release()."""
    def __init__(self):
        self.pages, self.log, self.holds, self.fails, self.models = {}, [], [], [], ['mock', 'mock-old']
        mock = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def reply(self, code, body, kind='application/json', headers=None):
                try:
                    self.send_response(code)
                    for k, v in {'content-type': kind, 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', **(headers or {})}.items():
                        self.send_header(k, v)
                    self.end_headers()
                    self.wfile.write(body.encode())
                except (BrokenPipeError, ConnectionResetError): pass
            def do_OPTIONS(self): self.reply(204, '')
            def do_GET(self):
                path = self.path.split('?')[0]
                if path.endswith('/models'):
                    return self.reply(200, json.dumps({'data': [{'id': m, 'created': 9 - i} for i, m in enumerate(mock.models)]}))
                page = mock.pages.get(path)
                if page is None: return self.reply(404, 'no')
                body, headers = page if isinstance(page, tuple) else (page, {})
                self.reply(200, body, 'text/html; charset=utf-8', headers)
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers['content-length'])))
                system, user = body['messages'][0]['content'], body['messages'][1]['content']
                if 'bilingual dictionary' in system:
                    mock.log.append({'kind': 'lookup', 'user': user})
                    return self.send_text(json.dumps({'translation': 'PALABRA', 'pos': 'sustantivo', 'meanings': ['UNO', 'DOS']}))
                if 'You analyze a web page' in system:
                    mock.log.append({'kind': 'profile'})
                    return self.send_text(json.dumps({'pageType': 'docs', 'topic': 'prueba', 'keepVerbatim': [], 'glossary': {}}))
                lang = MARK.get(re.search(r'text segments into (.+?)\.\n', system)[1], '??')
                items = json.loads(user)
                text = ' '.join(i['t'] for i in items)
                mock.log.append({'kind': 'tr', 'lang': lang, 'text': text, 'model': body['model'], 'at': time.time()})
                for h in mock.holds:
                    if h['lang'] == lang and h['sub'] in text: h['ev'].wait(60)
                for f in list(mock.fails):
                    if f['lang'] == lang and f['sub'] in text:
                        mock.fails.remove(f)
                        return self.reply(f['code'], f['body'])
                self.send_text(json.dumps({i['id']: mock.fake(lang, i['t']) for i in items}, ensure_ascii=False))
            def send_text(self, text):
                self.reply(200, json.dumps({'choices': [{'message': {'content': text}, 'finish_reason': 'stop'}]}))
        self.srv = ThreadingHTTPServer(('127.0.0.1', 0), H)
        self.srv.daemon_threads = True
        self.url = f'http://127.0.0.1:{self.srv.server_address[1]}'
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    @staticmethod
    def fake(lang, t):
        if 'SWAP' in t: # la IA reordena los dos grupos
            m = re.match(r'(.*?)<g0>(.*?)</g0>(.*?)<g1>(.*?)</g1>(.*)', t, re.S)
            if m: return f'{lang}:{m[1].upper()}<g1>{m[4].upper()}</g1>{m[3].upper()}<g0>{m[2].upper()}</g0>{m[5].upper()}'
        out = ''.join(p if TAG.fullmatch(p) else p.upper() for p in TAG.split(t))
        return f'{lang}:{out}'
    def hold(self, lang, sub=''):
        h = {'lang': lang, 'sub': sub, 'ev': threading.Event()}
        self.holds.append(h)
        return h
    def release(self, h):
        if h in self.holds: self.holds.remove(h)
        h['ev'].set()
    def fail(self, lang, sub, code, body): self.fails.append({'lang': lang, 'sub': sub, 'code': code, 'body': body})
    def asked(self, lang, sub=''): return [e for e in self.log if e['kind'] == 'tr' and e['lang'] == lang and sub in e['text']]
    def reset(self):
        for h in list(self.holds): self.release(h)
        self.fails.clear(); self.log.clear()


def wait(fn, secs=6):
    end = time.time() + secs
    while True:
        v = fn()
        if v or time.time() > end: return v
        time.sleep(0.1)


class Lab:
    def __init__(self, p, args=()):
        kw = {'executable_path': EXE} if EXE else {'channel': 'chromium'}
        self.ctx = p.chromium.launch_persistent_context(tempfile.mkdtemp(prefix='ait-lab-'), headless=True, viewport={'width': 1280, 'height': 720},
            args=['--enable-unsafe-extension-debugging', *args], # Sin --disable-component-update el Traductor puede bajar idiomas.
            ignore_default_args=['--disable-extensions', '--disable-component-update'], **kw)
        self.id = self.ctx.browser.new_browser_cdp_session().send('Extensions.loadUnpacked', {'path': EXT})['id']
        self.sw = self.ctx.service_workers[0] if self.ctx.service_workers else self.ctx.wait_for_event('serviceworker')
        self.mock = Mock()
        self.errors = []
        self.x = self.ctx.new_page() # página de la extensión desde donde se mandan mensajes
        self.x.goto(f'chrome-extension://{self.id}/descargar.html?pair=en>es&tab=0')
        time.sleep(1.5) # la instalación abre Opciones y elige el servicio
        for pg in self.ctx.pages:
            if pg != self.x: pg.close()

    def settings(self, **extra):
        s = {'provider': 'custom', 'services': {'custom': {'apiKey': '', 'baseUrl': self.mock.url + '/v1', 'model': 'mock'}},
             'targetLang': 'Español', 'contextFirst': False, 'useCache': False, **extra}
        self.x.evaluate('async (s) => { await chrome.storage.local.remove("history"); await chrome.storage.local.set({settings: s}); }', s)
        time.sleep(0.2)
    def stored(self): return self.x.evaluate('aitGetSettings()')
    def history(self): return self.x.evaluate('chrome.storage.local.get("history").then((r) => r.history || [])')

    def open(self, name, body, head='', lang='en', headers=None):
        self.mock.pages['/' + name] = (f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><title>{name}</title>'
            f'<style>body{{font-family:sans-serif}}</style>{head}</head><body>{body}</body></html>', headers or {})
        pg = self.ctx.new_page()
        pg.on('pageerror', lambda e: self.errors.append(f'{name}: {e}'))
        pg.goto(f'{self.mock.url}/{name}')
        time.sleep(0.4)
        return pg
    def send(self, pg, type, **extra):
        return self.x.evaluate('async ([u, m]) => { const t = (await chrome.tabs.query({})).find((t) => t.url === u); return chrome.tabs.sendMessage(t.id, m, {frameId: 0}); }',
            [pg.url, {'type': type, **extra}])
    def popup(self, pg):
        pop = self.ctx.new_page()
        pop.set_viewport_size({'width': 380, 'height': 600})
        pop.on('pageerror', lambda e: self.errors.append(f'popup: {e}'))
        pop.add_init_script('const u = %s, q = chrome.tabs.query.bind(chrome.tabs); chrome.tabs.query = async () => (await q({})).filter((t) => t.url === u); window.close = () => {};' % json.dumps(pg.url))
        pop.goto(f'chrome-extension://{self.id}/popup.html')
        time.sleep(0.6)
        return pop
    def options(self, init=''):
        op = self.ctx.new_page()
        op.on('pageerror', lambda e: self.errors.append(f'opciones: {e}'))
        op.on('dialog', lambda d: d.accept())
        if init: op.add_init_script(init)
        op.goto(f'chrome-extension://{self.id}/options.html')
        time.sleep(0.8)
        return op

    # Lo de Shadow DOM closed: fn se ejecuta con el elemento como `this`.
    def el(self, pg, cls, fn='function(){return this.textContent}', *args):
        cdp = self.ctx.new_cdp_session(pg)
        try:
            root = cdp.send('DOM.getDocument', {'depth': -1, 'pierce': True})['root']
            def find(n, inside=False):
                at = n.get('attributes', [])
                if inside and 'class' in at and cls in at[at.index('class') + 1].split(): return n
                for c in n.get('children', []):
                    r = find(c, inside)
                    if r: return r
                for c in n.get('shadowRoots', []):
                    r = find(c, inside or c.get('shadowRootType') == 'closed')
                    if r: return r
            n = find(root)
            if not n: return None
            obj = cdp.send('DOM.resolveNode', {'nodeId': n['nodeId']})['object']['objectId']
            return cdp.send('Runtime.callFunctionOn', {'objectId': obj, 'functionDeclaration': fn, 'arguments': [{'value': a} for a in args], 'returnByValue': True})['result'].get('value')
        finally:
            cdp.detach()
    def shown(self, pg, cls): return bool(self.el(pg, cls, 'function(){return this.checkVisibility()}'))
    def box(self, pg, cls): return self.el(pg, cls, 'function(){const r=this.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,b:r.bottom}}')
    def click(self, pg, cls):
        b = self.box(pg, cls)
        pg.mouse.click(b['x'] + b['w'] / 2, b['y'] + b['h'] / 2)
    def pick(self, pg, cls, value): self.el(pg, cls, 'function(v){this.value=v;this.dispatchEvent(new Event("change"))}', value)
    def card(self, pg): return self.el(pg, 'tarjeta__traduccion') or ''
    def card_done(self, pg, sub='ES:'): return wait(lambda: sub in self.card(pg) and self.shown(pg, 'tarjeta__acciones'))
    def card_open(self, pg): return bool(self.el(pg, 'tarjeta', 'function(){return this.matches(":popover-open")}'))
    def select(self, pg, sel): pg.evaluate('(s) => { const r = document.createRange(); r.selectNodeContents(document.querySelector(s)); getSelection().removeAllRanges(); getSelection().addRange(r); }', sel)


def cases(names):
    return [v for v in names.values() if getattr(v, '__code__', None) and v.__code__.co_varnames[:1] == ('lab',) and v.__code__.co_argcount == 1]


def run(cases, args=()):
    """Corre cada caso con páginas nuevas. Un caso devuelve [(qué se espera, si se cumple, lo que se vio), …]."""
    only = sys.argv[1:]
    bad = 0
    with sync_playwright() as p:
        lab = Lab(p, args)
        for fn in cases:
            if only and not any(o in fn.__name__ for o in only): continue
            lab.mock.reset(); lab.errors.clear()
            try:
                lab.settings()
                res = fn(lab)
                res.append(('sin excepciones en las páginas', not lab.errors, lab.errors[:3]))
            except Exception as e:
                res = [('el caso terminó', False, ''.join(traceback.format_exception(e))[-500:])]
            for what, ok, got in res:
                bad += not ok
                print(f"[{BROWSER}] {'OK   ' if ok else 'FALLA'} {fn.__name__}: {what}{'' if ok else f'  → {got!r}'}", flush=True)
            lab.mock.reset()
            for pg in lab.ctx.pages:
                if pg != lab.x: pg.close(run_before_unload=False)
        lab.ctx.close()
    print(f'[{BROWSER}] FALLAS: {bad}')
    sys.exit(1 if bad else 0)
