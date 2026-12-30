# Tarjeta de la selección: todos sus botones, los campos donde se escribe y los errores.
import time
from lab import cases, run, wait
BODY = '''<p id="a">Select this sentence with the mouse to translate it.</p><p id="b">Another paragraph behind the card.</p>
<textarea id="ta" rows="2" cols="50">Hola, gracias por la respuesta.</textarea><input id="in" value="buscar algo"><button id="btn">Otro control</button>
<div id="ce" contenteditable="true"><p><span>uno dos tres cuatro</span></p></div>'''
val = lambda pg, id='ta': pg.evaluate('(i) => document.getElementById(i).value', id)
def abrir(lab, name, sel='#a', **kw):
    pg = lab.open(name, BODY, **kw); lab.select(pg, sel); lab.send(pg, 'selection', text=''); lab.card_done(pg, 'ES:' if sel == '#a' else ':'); return pg
def campo(lab, name, lang='en', id='ta'):
    pg = lab.open(name, BODY, lang=lang); pg.focus('#' + id); pg.evaluate('(i) => document.getElementById(i).select()', id)
    lab.send(pg, 'selection', text=''); return pg

def boton_con_mouse(lab):
    pg = lab.open('c1', BODY); pg.dblclick('#a'); pg.click('#a', click_count=3); time.sleep(0.4)
    seen = lab.shown(pg, 'boton'); lab.click(pg, 'boton'); ok = lab.card_done(pg)
    return [('aparece el botón', seen, seen), ('abre la tarjeta traducida', ok, lab.card(pg))]

def cerrar_de_tres_formas(lab):
    pg = abrir(lab, 'c2'); a = lab.card_open(pg); pg.keyboard.press('Escape'); time.sleep(0.2); b = lab.card_open(pg)
    lab.send(pg, 'selection', text=''); lab.card_done(pg); lab.click(pg, 'tarjeta__cerrar'); time.sleep(0.2); c = lab.card_open(pg)
    lab.send(pg, 'selection', text=''); lab.card_done(pg); pg.mouse.click(1200, 700); time.sleep(0.2); d = lab.card_open(pg)
    return [('Escape, ✕ y clic afuera cierran', [a, b, c, d] == [True, False, False, False], [a, b, c, d])]

def copiar(lab):
    pg = abrir(lab, 'c3'); lab.ctx.grant_permissions(['clipboard-read', 'clipboard-write'], origin=lab.mock.url)
    lab.click(pg, 'tarjeta__copiar'); time.sleep(0.4); t = pg.evaluate('navigator.clipboard.readText()')
    return [('copia la traducción', t.startswith('ES:SELECT'), t), ('avisa', bool(lab.el(pg, 'tarjeta__aviso')), '')]

def idioma_de_la_tarjeta(lab):
    pg = abrir(lab, 'c4'); lab.pick(pg, 'tarjeta__destino', 'Français'); ok = lab.card_done(pg, 'FR:')
    return [('traduce a ese idioma', ok, lab.card(pg)), ('no cambia los ajustes', lab.stored()['targetLang'] == 'Español', '')]

def editar(lab):
    pg = abrir(lab, 'c5'); lab.click(pg, 'tarjeta__edita'); pg.keyboard.press('Control+a'); pg.keyboard.type('Edited words here now'); pg.keyboard.press('Control+Enter')
    ok = lab.card_done(pg, 'ES:EDITED'); lab.click(pg, 'tarjeta__edita'); lab.click(pg, 'tarjeta__anular'); vis = lab.shown(pg, 'tarjeta__original')
    return [('Ctrl+Enter traduce lo editado', ok, lab.card(pg)), ('Cancelar vuelve al original', vis, vis)]

def cambiar_idioma_mientras_edita(lab):
    pg = abrir(lab, 'c6'); lab.click(pg, 'tarjeta__edita'); pg.keyboard.press('Control+a'); pg.keyboard.type('Draft not sent yet'); lab.pick(pg, 'tarjeta__destino', 'Français'); lab.card_done(pg, 'FR:')
    lab.click(pg, 'tarjeta__edita'); v = lab.el(pg, 'tarjeta__texto', 'function(){return this.value}')
    return [('no se pierde lo escrito', v == 'Draft not sent yet' or 'DRAFT' in lab.card(pg), [v, lab.card(pg)])]

def error_permite_reeditar(lab):
    pg = abrir(lab, 'c7'); lab.click(pg, 'tarjeta__edita'); lab.el(pg, 'tarjeta__texto', 'function(){this.value="word ".repeat(1100)}'); pg.keyboard.press('Control+Enter'); time.sleep(0.6)
    return [('tras un error se puede volver a editar', lab.shown(pg, 'tarjeta__edita'), lab.card(pg))]

def tecla_mientras_edita(lab):
    pg = abrir(lab, 'c8'); lab.click(pg, 'tarjeta__edita')
    pg.evaluate('document.getElementById("b").style.cssText = "position:fixed;top:600px;left:20px"'); pg.mouse.move(60, 625); pg.keyboard.press('Control'); time.sleep(1)
    t = pg.text_content('#b')
    return [('Ctrl al editar no traduce la página de atrás', not t.startswith('ES:'), t)]

def reemplazar_textarea(lab):
    pg = campo(lab, 'c9'); lab.card_done(pg, 'EN:'); lab.click(pg, 'tarjeta__cambiar'); time.sleep(0.3); a = val(pg); pg.keyboard.press('Control+z'); time.sleep(0.2); b = val(pg)
    return [('reemplaza (al idioma de la página)', a.startswith('EN:HOLA'), a), ('Ctrl+Z lo deshace', b.startswith('Hola'), b)]

def reemplazar_solo_lectura(lab):
    pg = campo(lab, 'c10'); lab.card_done(pg, 'EN:'); pg.evaluate('document.getElementById("ta").readOnly = true'); lab.click(pg, 'tarjeta__cambiar'); time.sleep(0.3)
    return [('no escribe en un campo de solo lectura', val(pg).startswith('Hola'), val(pg))]

def reemplazar_con_espacios(lab):
    pg = lab.open('c11', BODY); pg.focus('#ce')
    pg.evaluate('() => { const n = document.querySelector("#ce span").firstChild; const r = document.createRange(); r.setStart(n, 3); r.setEnd(n, 8); getSelection().removeAllRanges(); getSelection().addRange(r); }')
    lab.send(pg, 'selection', text=''); wait(lambda: lab.shown(pg, 'tarjeta__cambiar')); time.sleep(0.4); lab.click(pg, 'tarjeta__cambiar'); time.sleep(0.4); t = pg.text_content('#ce').replace('\u00a0', ' ')
    pg.keyboard.press('Control+z'); time.sleep(0.2); z = pg.text_content('#ce').replace('\u00a0', ' ')
    return [('no pega las palabras', t.startswith('uno ') and t.endswith(' tres cuatro'), t), ('Ctrl+Z lo deshace', z == 'uno dos tres cuatro', z)]

def idioma_de_pagina_desconocido(lab):
    pg = campo(lab, 'c12', lang='sr'); wait(lambda: ':' in lab.card(pg)); t = lab.card(pg)
    return [('página en un idioma fuera de la lista: usa el destino elegido', t.startswith('ES:'), t)]

def escape_devuelve_foco(lab):
    pg = campo(lab, 'c13'); lab.card_done(pg, 'EN:'); pg.keyboard.press('Escape'); time.sleep(0.2); f = pg.evaluate('document.activeElement.id')
    return [('el foco vuelve al campo', f == 'ta', f)]

def palabra(lab):
    pg = lab.open('c14', BODY); pg.dblclick('#b', position={'x': 20, 'y': 8}); time.sleep(0.4); lab.click(pg, 'boton'); lab.card_done(pg, 'PALABRA')
    return [('tipo y significados', 'sustantivo' in (lab.el(pg, 'tarjeta__tipo') or '') and 'UNO' in lab.el(pg, 'tarjeta__significados'), lab.card(pg))]

CT = "() => { translatorPresent = true; callChromeTranslator = async (s, texts) => ({ texts: texts.map((t) => 'CT:' + t) }); }"
LARGO = '<div id="a">' + '<p>A long paragraph about rivers and towns that goes on for a while to fill the card completely.</p>' * 40 + '</div>'
def tarjeta_de_seleccion_larga(lab):
    pg = lab.open('c15', LARGO); lab.select(pg, '#a'); lab.send(pg, 'selection', text=''); lab.card_done(pg); b = lab.box(pg, 'tarjeta')
    return [('si la selección termina fuera de la vista, la tarjeta igual se ve', b['y'] >= 0 and b['b'] <= 720, b)]

def comparar_entra_en_pantalla(lab):
    lab.sw.evaluate(CT); lab.settings(); pg = lab.open('c15b', LARGO.replace('<div id="a">', '<div id="a" style="height:300px;overflow:hidden">')); time.sleep(0.4)
    lab.select(pg, '#a'); pg.evaluate('getSelection().getRangeAt(0).setEnd(document.querySelectorAll("#a p")[39].firstChild, 5)'); pg.evaluate('document.querySelector("#a").style.cssText = "font-size:2px;line-height:3px"')
    lab.send(pg, 'selection', text=''); lab.card_done(pg); a = lab.box(pg, 'tarjeta'); can = lab.shown(pg, 'tarjeta__comparar'); lab.click(pg, 'tarjeta__comparar'); wait(lambda: 'CT:' in (lab.el(pg, 'tarjeta__otra') or '')); time.sleep(0.2); b = lab.box(pg, 'tarjeta')
    return [('ofrece comparar y entra', can and a['b'] <= 720, a), ('comparando, la tarjeta entra en la pantalla', b['b'] <= 720, b)]

def comparar_con_limite(lab):
    lab.sw.evaluate("() => { translatorPresent = true; callChromeTranslator = async () => { throw new Error('RATE_LIMIT:6'); }; }"); lab.settings()
    pg = lab.open('c16', BODY); time.sleep(0.4); lab.select(pg, '#a'); lab.send(pg, 'selection', text=''); lab.card_done(pg); lab.click(pg, 'tarjeta__comparar'); time.sleep(0.8); t = lab.el(pg, 'tarjeta__otra')
    return [('el límite se explica, no sale RATE_LIMIT', 'RATE_LIMIT' not in t, t)]

SIN_PAR = "() => { callChromeTranslator = async () => ({ texts: null, availability: 'downloadable', pair: 'en>es' }); callLLM = async () => { throw aitFatal('Gemini Nano: no'); }; }"
def descargar_idioma(lab):
    lab.sw.evaluate(SIN_PAR); lab.settings(provider='chrome')
    pg = lab.open('c17', BODY); lab.select(pg, '#a'); lab.send(pg, 'selection', text=''); wait(lambda: lab.shown(pg, 'tarjeta__bajar')); vis = lab.shown(pg, 'tarjeta__bajar')
    b = lab.box(pg, 'tarjeta__bajar'); pg.mouse.dblclick(b['x'] + 10, b['y'] + 10); time.sleep(1.2); n = lab.x.evaluate("chrome.tabs.query({}).then((l) => l.filter((t) => (t.url || t.pendingUrl).includes('descargar.html')).length - 1)")
    pg.bring_to_front(); pg.keyboard.press('Escape'); time.sleep(0.3); shut = not lab.card_open(pg); lab.send(pg, 'downloaded'); time.sleep(0.8)
    return [('ofrece descargar', vis, vis), ('doble clic abre una sola ventana', n == 1, n), ('cerrada con Escape, la descarga no la reabre', shut and not lab.card_open(pg), [shut, lab.card_open(pg)])]

run(cases(globals()))
