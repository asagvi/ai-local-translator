# El popup de verdad: cada control, Recientes y lo que pasa con él abierto.
import time
from lab import cases, run, wait
P = '<p id="a">The quick brown fox jumps over the lazy dog.</p>'
txt = lambda pg: pg.text_content('#a')
def con_recientes(lab, name):
    lab.settings(keepRecent=True)
    lab.x.evaluate('''chrome.storage.local.set({history: [{o:'first note, one',t:'=PRIMERA "nota"',lang:'Español',at:Date.now()},{o:'second',t:'segunda',lang:'Español',at:Date.now()}]})''')
    pg = lab.open(name, P); pop = lab.popup(pg)
    if not pop.evaluate('document.getElementById("recent").open'): pop.click('#recent summary')
    return pg, pop
sw = lambda pop, id: pop.evaluate('(i) => document.getElementById(i).click()', id)

def boton_principal(lab):
    pg = lab.open('p1', P); pop = lab.popup(pg); a = pop.text_content('#main'); pop.click('#main'); wait(lambda: txt(pg).startswith('ES:')); time.sleep(1); b = pop.text_content('#main'); st = pop.text_content('#status')
    pop.click('#main'); time.sleep(0.4); c = txt(pg)
    return [('traduce y vuelve', c.startswith('The') and a != b, [a, b, c]), ('dice el resultado', bool(st), st)]

def interruptores(lab):
    pg = lab.open('p2', P); pop = lab.popup(pg); sw(pop, 'bilingual'); time.sleep(0.3); sw(pop, 'articleOnly'); time.sleep(0.3); sw(pop, 'always'); wait(lambda: 'ES:' in txt(pg)); s = lab.stored()
    sw(pop, 'always'); time.sleep(0.3)
    return [('bilingüe, solo el artículo y siempre se guardan', s['bilingual'] and s['articleOnly'] and s['alwaysSites'] == ['127.0.0.1'], s['alwaysSites']), ('siempre: traduce en el momento', 'ES:' in pg.text_content('body'), ''),
            ('siempre: se puede sacar', lab.stored()['alwaysSites'] == [], '')]

def dos_interruptores_seguidos(lab):
    pg = lab.open('p3', P); pop = lab.popup(pg); pop.evaluate('() => { document.getElementById("bilingual").click(); document.getElementById("articleOnly").click(); }'); time.sleep(0.6); s = lab.stored()
    return [('dos cambios seguidos se guardan los dos', s['bilingual'] and s['articleOnly'], [s['bilingual'], s['articleOnly']])]

def original_con_pendientes(lab):
    pg = lab.open('p4', P); m = lab.mock; h = m.hold('ES'); pop = lab.popup(pg); pop.click('#main'); wait(lambda: m.asked('ES')); time.sleep(1); pop.click('#main'); time.sleep(1.2)
    st, bar = pop.text_content('#status'), pop.is_visible('#bar'); m.release(h)
    return [('en el original no muestra avance', not bar, [st, bar])]

def origen_elegido_y_descarga(lab):
    lab.settings(provider='chrome'); pg = lab.open('p5', P)
    lab.ctx.add_init_script('if (location.pathname === "/popup.html") globalThis.Translator = { availability: async (o) => (o.sourceLanguage === "de" ? "downloadable" : "available") };')
    lab.send(pg, 'source', lang='Deutsch'); pop = lab.popup(pg); time.sleep(0.4); v = pop.input_value('#src')
    return [('el origen elegido se ve', v == 'Deutsch', v), ('mira la descarga de ese origen (de→es)', pop.is_visible('#dl'), 'no ofrece descargar')]

def recientes_buscar_copiar_borrar(lab):
    pg, pop = con_recientes(lab, 'p6'); n = pop.locator('.reciente').count(); pop.fill('#recentSearch', 'NOTE one'); f = pop.locator('.reciente').count(); pop.fill('#recentSearch', 'zzz'); e = pop.is_visible('#recentEmpty'); pop.fill('#recentSearch', '')
    pop.locator('.reciente__acciones .popup__enlace').first.click(); time.sleep(0.2); c = pop.evaluate('navigator.clipboard.readText().catch((e) => e.message)')
    with pop.expect_download() as d: pop.click('#exportCsv')
    csv = open(d.value.path(), encoding='utf-8').read()
    with pop.expect_download() as d: pop.click('#exportAnki')
    anki = open(d.value.path(), encoding='utf-8').read()
    pop.locator('.reciente__borrar:not(.reciente__fav)').first.click(); time.sleep(0.3); left = len(lab.history()); pop.click('#recentClear'); time.sleep(0.3); z = len(lab.history())
    return [('lista y buscador', [n, f, e] == [2, 1, True], [n, f, e]), ('copiar', 'PRIMERA' in c or 'denied' in c.lower(), c), ('CSV sin fórmula y Anki', "'=PRIMERA" in csv and '\tsegunda' in anki, [csv, anki]), ('borrar una y todo', [left, z] == [1, 0], [left, z])]

def recientes_llega_otra(lab):
    pg, pop = con_recientes(lab, 'p7'); lab.select(pg, '#a'); lab.send(pg, 'selection', text=''); lab.card_done(pg); wait(lambda: len(lab.history()) == 3); time.sleep(0.3)
    seen = pop.locator('.reciente').count(); pop.locator('.reciente__fav').last.click(); time.sleep(0.4); h = lab.history()
    return [('fijar una no borra la que llegó', len(h) == 3, [x['o'][:12] for x in h]), ('la lista abierta se actualiza', seen == 3, seen)]

def apagar_recientes(lab):
    pg, pop = con_recientes(lab, 'p8'); sw(pop, 'keepRecent'); time.sleep(0.5)
    return [('apagar borra la lista', lab.history() == [], lab.history())]

def foco_al_borrar_la_ultima(lab):
    pg, pop = con_recientes(lab, 'p9')
    for _ in range(2): pop.locator('.reciente__borrar:not(.reciente__fav)').first.click(); time.sleep(0.3)
    f = pop.evaluate('document.activeElement.tagName')
    return [('el foco no se pierde al borrar la última', f != 'BODY', f)]

def tamano_y_enlaces(lab):
    pg = lab.open('p10', P); pop = lab.popup(pg); w = pop.evaluate('[document.documentElement.scrollWidth, innerWidth, document.body.offsetHeight]')
    pop.click('#opts'); op = wait(lambda: pop.evaluate('1') and [p for p in lab.ctx.pages if p.url.endswith('options.html')])
    return [('entra en 600 px y sin desborde', w[0] <= w[1] and w[2] <= 600, w), ('Ajustes abre Opciones', bool(op), '')]

def pagina_interna(lab):
    pop = lab.popup(lab.x)
    return [('avisa que no se puede', pop.is_visible('#unsupported') and not pop.is_visible('#controls'), '')]

def sitio_siempre_automatico(lab):
    lab.settings(alwaysSites=['127.0.0.1']); pg = lab.open('p12', P); a = wait(lambda: txt(pg).startswith('ES:'), 3)
    es = lab.open('p13', P, lang='es'); time.sleep(0.8); lab.settings(alwaysSites=['127.0.0.1'], neverSites=['127.0.0.1']); nv = lab.open('p14', P); time.sleep(0.8)
    return [('se traduce sola', a, txt(pg)), ('no si ya está en ese idioma', txt(es).startswith('The'), ''), ('«nunca» gana', txt(nv).startswith('The'), '')]

run(cases(globals()))
