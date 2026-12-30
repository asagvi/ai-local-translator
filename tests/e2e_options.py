# Opciones: cada control, lo que se guarda y lo que se pisa.
import time
from lab import cases, run, wait
CHECKS = ['showBadge', 'bilingual', 'articleOnly', 'selectionButton', 'keepRecent', 'useCache', 'contextFirst']
click = lambda op, id: op.evaluate('(i) => document.getElementById(i).click()', id)
radio = lambda op, v: op.evaluate('(v) => document.querySelector(`.servicio__radio[value="${v}"]`).click()', v)
def guardar(op): op.click('#save'); time.sleep(0.4)

def todo_se_guarda(lab):
    op = lab.options(); before = {c: op.is_checked('#' + c) for c in CHECKS}
    for c in CHECKS: click(op, c)
    op.select_option('#hoverKey', 'Alt'); op.select_option('#langPick', 'Deutsch'); op.click('#advanced summary')
    for f, v in {'style': 'casual', 'glossary': 'a = b', 'skipSelectors': '.x', 'maxChars': '3000', 'concurrency': '2', 'neverSites': 'bank.com'}.items(): op.fill('#' + f, v)
    warn = op.text_content('#msg'); guardar(op); ok = op.text_content('#msg'); s = lab.stored(); op.reload(); time.sleep(0.8); after = {c: op.is_checked('#' + c) for c in CHECKS}
    return [('interruptores', all(before[c] != after[c] for c in CHECKS), [before, after]), ('campos', [s['hoverKey'], s['targetLang'], s['style'], s['glossary'], s['maxChars'], s['neverSites']] == ['Alt', 'Deutsch', 'casual', 'a = b', 3000, ['bank.com']], s), ('avisa sin guardar y guardado', warn != ok, [warn, ok])]

def opciones_viejas_pisan_popup(lab):
    op = lab.options(); pg = lab.open('o1', '<p>Hello there world.</p>'); pop = lab.popup(pg); pop.select_option('#lang', 'Français'); time.sleep(0.3); pop.evaluate('document.getElementById("always").click()'); time.sleep(0.4)
    op.bring_to_front(); op.click('#advanced summary'); op.fill('#style', 'formal'); guardar(op); s = lab.stored()
    return [('guardar otra cosa no revierte lo cambiado en el popup', s['targetLang'] == 'Français' and s['alwaysSites'] == ['127.0.0.1'], [s['targetLang'], s['alwaysSites']])]

def probar_no_guarda(lab):
    op = lab.options(); op.click('#advanced summary'); op.fill('#glossary', 'borrador = draft'); op.click('#testBtn'); wait(lambda: op.is_visible('#test')); g = lab.stored()['glossary']
    return [('Probar funciona', 'ES:' in op.text_content('#test'), op.text_content('#test')), ('Probar no guarda lo que no se guardó', g == '', g)]

def probar_apenas_se_pega(lab):
    lab.settings(services={}); op = lab.options(); op.fill('#baseUrl', lab.mock.url + '/v1'); op.click('#testBtn'); wait(lambda: op.is_visible('#test')); time.sleep(0.8)
    return [('probar apenas se escribe la dirección funciona', 'ES:' in op.text_content('#test'), [op.text_content('#test'), op.input_value('#model')])]

def direccion_sin_http(lab):
    lab.settings(services={}); op = lab.options(); op.fill('#baseUrl', lab.mock.url.replace('http://', '') + '/v1'); op.keyboard.press('Tab'); time.sleep(0.8); a = op.text_content('#modelHint'); op.fill('#model', 'mock') if op.is_visible('#model') else None
    op.click('#testBtn'); wait(lambda: op.is_visible('#test')); b = op.text_content('#test')
    return [('sin http:// el error se entiende', not any(w in a + b for w in ('URL is invalid', 'Failed to', 'Invalid URL')), [a, b])]

def sitios_como_se_copian(lab):
    op = lab.options(); op.fill('#alwaysSites', 'https://Example.COM/news\nhttp://localhost:3000/\nwww.reddit.com'); guardar(op)
    r = op.evaluate('''async () => { const l = (await aitGetSettings()).alwaysSites; return [l, aitHostMatches(l, 'example.com'), aitHostMatches(l, 'localhost')]; }''')
    return [('mayúsculas', r[1], r[0]), ('puerto', r[2], r[0])]

def valores_fuera_de_rango(lab):
    op = lab.options(); op.click('#advanced summary'); op.fill('#maxChars', '99999'); guardar(op); v = [op.input_value('#maxChars'), lab.stored()['maxChars']]
    return [('el campo muestra lo que quedó guardado', v[0] == str(v[1]), v)]

def otro_idioma(lab):
    lab.settings(provider='chrome'); op = lab.options(); op.select_option('#langPick', '__otro'); op.fill('#targetLang', 'Klingon'); a = op.get_attribute('#langStatus', 'class'); op.fill('#targetLang', 'Polaco'); b = op.get_attribute('#langStatus', 'class')
    return [('reconoce o avisa', 'error' in a and 'ok' in b, [a, b])]

def borradores_por_servicio(lab):
    op = lab.options(); radio(op, 'openai'); op.fill('#apiKey', 'sk-prueba'); radio(op, 'anthropic'); a = op.input_value('#apiKey'); radio(op, 'openai'); b = op.input_value('#apiKey'); op.click('#showKey'); t = op.get_attribute('#apiKey', 'type'); radio(op, 'custom'); c = op.input_value('#baseUrl')
    return [('cada servicio con su key', [a, b] == ['', 'sk-prueba'] and c == lab.mock.url + '/v1', [a, b, c]), ('Mostrar', t == 'text', t)]

MODELS = '''if (location.pathname === '/options.html') { const s = chrome.runtime.sendMessage.bind(chrome.runtime); chrome.runtime.sendMessage = async (m) => m.type === 'models'
  ? { ok: true, models: Array.from({ length: 30 }, (_, i) => (i % 3 ? 'pago/m' : 'libre/m') + i), free: Array.from({ length: 10 }, (_, i) => 'libre/m' + i * 3), translation: ['pago/m1', 'libre/m3'], recommended: '' } : s(m); }'''
def selector_de_modelos(lab):
    lab.settings(provider='openrouter', services={'openrouter': {'apiKey': 'k', 'baseUrl': '', 'model': 'pago/m4'}}); op = lab.options(MODELS); vis = lambda: op.locator('.selector__opcion:not([hidden])').count(); act = lambda: op.evaluate('() => { const a = picker.active; return a && [a.dataset.value, a.hidden]; }')
    op.click('#modelBtn'); a = vis(); op.keyboard.type('libre 3'); b = vis(); op.fill('#modelSearch', ''); op.click('#modelFree'); c = vis(); op.click('#modelTranslation'); d = vis(); op.click('#modelTranslation')
    op.keyboard.press('Escape'); foc = op.evaluate('document.activeElement.id'); op.keyboard.press('ArrowDown'); hid = act(); op.keyboard.press('Enter'); time.sleep(0.2); v = op.input_value('#model')
    op.click('#modelBtn'); op.click('#modelCount'); time.sleep(0.2); opened = op.is_visible('#modelPanel')
    return [('lista, buscador y filtros', [a, c, d] == [30, 10, 1] and 0 < b < 10, [a, b, c, d]), ('Escape devuelve el foco', foc == 'modelBtn', foc), ('el activo es una fila visible', bool(hid) and not hid[1], [hid, v]), ('un clic en el contador no cierra el panel', opened, opened)]

def estado_local_viejo(lab):
    lab.settings(provider='chrome'); op = lab.options('''globalThis.Translator = { availability: (o) => new Promise((r) => setTimeout(() => r(o.targetLanguage === 'fr' ? 'downloadable' : 'available'), o.targetLanguage === 'fr' ? 900 : 50)) };''')
    op.select_option('#langPick', 'Français'); op.select_option('#langPick', 'Deutsch'); time.sleep(1.4); t = op.get_attribute('#localStatus', 'class')
    return [('queda el estado del último idioma', 'ok' in t, [t, op.text_content('#localStatus')])]

def tema_cache_y_ancho(lab):
    op = lab.options(); op.evaluate('document.querySelector(".tema__radio[value=dark]").click()'); op.reload(); time.sleep(0.6); th = op.evaluate('document.documentElement.dataset.theme'); op.click('#advanced summary'); op.click('#clearCache'); time.sleep(0.3); cs = op.text_content('#cacheStatus'); r = []
    for w in (1280, 400): op.set_viewport_size({'width': w, 'height': 720}); r.append(op.evaluate('document.documentElement.scrollWidth <= innerWidth'))
    op.evaluate('document.querySelector(".tema__radio[value=auto]").click()')
    return [('el tema queda', th == 'dark', th), ('borrar guardadas responde', bool(cs), cs), ('sin desborde a 1280 y 400', all(r), r)]

# Gemini simulado dentro del service worker: su dirección es fija. Solo responden los modelos de `vivos`; la lista trae `lista`.
GEMINI = '''([vivos, lista]) => { self.realFetch ??= fetch; self.pedidos = []; const json = (o, status = 200) => new Response(JSON.stringify(o), { status });
  self.fetch = async (url, init) => { if (!String(url).includes('generativelanguage.googleapis.com')) return realFetch(url, init);
    const id = /models\\/([^:?]+):/.exec(url)?.[1]; self.pedidos.push(id || 'lista');
    if (!id) return lista ? json({ models: lista.map((m) => ({ name: 'models/' + m, supportedGenerationMethods: ['generateContent'] })) }) : json({ error: { message: 'caído' } }, 500);
    if (!vivos.includes(id)) return json({ error: { message: `This model models/${id} is no longer available.`, status: 'NOT_FOUND' } }, 404);
    const items = JSON.parse(JSON.parse(init.body).contents[0].parts[0].text);
    return json({ candidates: [{ content: { parts: [{ text: JSON.stringify(Object.fromEntries(items.map((i) => [i.id, 'ES:' + i.t.toUpperCase()]))) }] } }] }); }; }'''
def con_gemini(lab, vivos, lista, provider='gemini', model='gemini-2.0-flash-lite'):
    lab.sw.evaluate(GEMINI, [vivos, lista]); lab.settings(provider=provider, services={'gemini': {'apiKey': 'k', 'baseUrl': '', 'model': model}, 'openai': {'apiKey': 'o', 'baseUrl': '', 'model': 'gpt-x'}})
pedidos = lambda l: l.sw.evaluate('self.pedidos')
modelos = lambda l: {k: v['model'] for k, v in l.stored()['services'].items()}
P = '<p id="a">The quick brown fox jumps over the lazy dog.</p>'

def modelo_retirado_se_cambia_solo(lab):
    con_gemini(lab, ['gemini-flash-lite-latest'], ['gemini-2.0-flash-lite', 'gemini-3.8-flash', 'gemini-flash-lite-latest']); pg = lab.open('m1', P); lab.send(pg, 'translate'); wait(lambda: 'ES:' in pg.text_content('#a')); st = lab.send(pg, 'status')
    return [('la página se traduce', pg.text_content('#a').startswith('ES:') and not st['error'], [pg.text_content('#a'), st]), ('guarda el recomendado y no toca otro servicio', modelos(lab) == {'gemini': 'gemini-flash-lite-latest', 'openai': 'gpt-x'}, modelos(lab)), ('una sola vuelta', pedidos(lab) == ['gemini-2.0-flash-lite', 'lista', 'gemini-flash-lite-latest'], pedidos(lab))]

def modelo_retirado_con_chrome_y_gemini(lab):
    con_gemini(lab, ['gemini-3.5-flash-lite'], ['gemini-3.8-flash', 'gemini-3.5-flash-lite'], provider='hybrid')
    lab.sw.evaluate("() => { callChromeTranslator = async () => ({ texts: null, availability: 'downloadable' }); }"); pg = lab.open('m4', P); lab.send(pg, 'translate'); wait(lambda: 'ES:' in pg.text_content('#a')); s = lab.stored()
    return [('traduce, guarda y sigue en Chrome + Gemini', pg.text_content('#a').startswith('ES:') and s['provider'] == 'hybrid' and modelos(lab)['gemini'] == 'gemini-3.5-flash-lite', [pg.text_content('#a'), s['provider'], modelos(lab), lab.send(pg, 'status')])]

def modelo_retirado_sin_reemplazo(lab):
    r = []
    for name, vivos, lista in (('m2', [], None), ('m3', [], ['gemini-3.8-flash'])):
        con_gemini(lab, vivos, lista); pg = lab.open(name, P); lab.send(pg, 'translate'); wait(lambda: lab.send(pg, 'status')['error']); r.append((lab.send(pg, 'status')['error'], modelos(lab)['gemini'], len(pedidos(lab))))
    return [('muestra el error 404, no guarda otro y no insiste', all('404' in str(e) and m == 'gemini-2.0-flash-lite' and n <= 3 for e, m, n in r), r)]

def probar_con_modelo_retirado(lab):
    con_gemini(lab, ['gemini-flash-lite-latest'], ['gemini-2.0-flash-lite', 'gemini-flash-lite-latest']); op = lab.options(); op.click('#testBtn'); wait(lambda: op.is_visible('#test') or '404' in (op.text_content('#testStatus') or '')); t = op.text_content('#testStatus') + op.text_content('#test')
    return [('Probar dice que ese modelo no está y no guarda nada', '404' in t and modelos(lab)['gemini'] == 'gemini-2.0-flash-lite', [t, modelos(lab)])]

run(cases(globals()))
