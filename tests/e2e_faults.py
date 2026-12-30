# El servicio saturado (503) y la extensión actualizada con pestañas abiertas. Tarda ~80 s: las esperas son las reales.
import time
from lab import EXT, cases, run, wait
P = ''.join(f'<p id="p{i}">Paragraph number {i} of %s talks about the lazy dog.</p>' for i in range(3))
SATURADO = '{"error":{"message":"This model is currently experiencing high demand."}}'

def servicio_saturado(lab):
    m = lab.mock; veces = lambda sub: len(m.asked('ES', sub)); txt = lambda pg: pg.text_content('#p0')
    for sub, n in (('corta', 3), ('larga', 20)):
        for _ in range(n): m.fail('ES', sub, 503, SATURADO)
    a = lab.open('corta', P.replace('%s', 'corta')); b = lab.open('larga', P.replace('%s', 'larga')); t = time.time()
    lab.send(a, 'translate'); lab.send(b, 'translate'); wait(lambda: veces('corta')); time.sleep(0.8); aviso = lab.el(a, 'msg'); st = lab.send(a, 'status')
    wait(lambda: 'ES:' in txt(a), 45); ta = time.time() - t; ea = lab.send(a, 'status')
    wait(lambda: lab.send(b, 'status')['errors'], 60); tb = time.time() - t; n = veces('larga'); time.sleep(3); eb = lab.send(b, 'status')
    return [('cuenta regresiva y nada marcado como error', aviso in lab.x.evaluate("[3, 4, 5].map((s) => aitT('badgeBusy', s, 0, 3))") and st['pending'] == 3 and not st['errors'], [aviso, st]),
        ('tras 3 caídas sigue y termina', 'ES:' in txt(a) and ea['done'] == 3 and 34 < ta < 42, [txt(a), ea, ta]),
        ('si no vuelve, a los 75 s queda sin traducir y no insiste', eb['errors'] == 3 and eb['pending'] == 0 and 74 < tb < 85 and n == veces('larga') == 5, [eb, tb, n, veces('larga')])]

def varios_lotes_saturados(lab):
    lab.settings(maxChars=500, concurrency=3); m = lab.mock
    for _ in range(3): m.fail('ES', '', 503, SATURADO)
    pg = lab.open('lotes', ''.join(f'<p id="p{i}">{i} {"The quick brown fox jumps. " * 15}</p>' for i in range(4))); t = time.time(); lab.send(pg, 'translate')
    ok = wait(lambda: lab.send(pg, 'status')['done'] == 4, 12)
    return [('tres lotes caídos a la vez cuentan como una sola espera', bool(ok) and time.time() - t < 9, [lab.send(pg, 'status'), time.time() - t])]

# Último: recarga la extensión y deja sin efecto la página y el service worker del laboratorio.
def extension_actualizada_con_pestanas_abiertas(lab):
    pgs = {k: lab.open('vieja-' + k, P.replace('%s', k)) for k in ('quieta', 'cambia', 'boton', 'tarjeta', 'tecla')}
    for pg in pgs.values():
        pg.evaluate('window.orig = document.querySelector("#p0").textContent'); lab.send(pg, 'translate'); wait(lambda: 'ES:' in pg.text_content('#p0'))
    lab.select(pgs['tarjeta'], '#p1'); lab.send(pgs['tarjeta'], 'selection', text=''); lab.card_done(pgs['tarjeta'], ':')
    lab.ctx.browser.new_browser_cdp_session().send('Extensions.loadUnpacked', {'path': EXT}); time.sleep(2)
    vivo = lambda pg: [c for c in ('pill', 'boton', 'tarjeta') if lab.el(pg, c, 'function(){return true}')]
    pg = pgs['cambia']; pg.evaluate('document.body.insertAdjacentHTML("beforeend", "<p>New paragraph after the update.</p>")'); time.sleep(1); r = [('contenido nuevo: se apaga y lo traducido queda', not vivo(pg) and 'ES:' in pg.text_content('#p0'), [vivo(pg), pg.text_content('#p0')])]
    pg = pgs['boton']; pg.bring_to_front(); lab.click(pg, 'tg'); time.sleep(0.3); r.append(('"Ver original" igual funciona', pg.evaluate('document.querySelector("#p0").textContent === orig') and not vivo(pg), [pg.text_content('#p0'), vivo(pg)]))
    pg = pgs['tarjeta']; pg.bring_to_front(); lab.click(pg, 'tarjeta__copiar') if lab.box(pg, 'tarjeta__copiar') else lab.el(pg, 'tarjeta__acciones', 'function(){this.querySelector("button").click()}'); time.sleep(0.3); r.append(('la tarjeta abierta se cierra', 'tarjeta' not in vivo(pg), vivo(pg)))
    pg = pgs['quieta']; pg.bring_to_front(); b = pg.locator('#p1').bounding_box(); pg.mouse.dblclick(b['x'] + 60, b['y'] + 8); time.sleep(0.4); r.append(('al seleccionar no aparece un botón roto', 'boton' not in vivo(pg), vivo(pg)))
    pg = pgs['tecla']; pg.bring_to_front(); b = pg.locator('#p1').bounding_box(); pg.mouse.move(b['x'] + 60, b['y'] + 8); pg.keyboard.press('Control'); time.sleep(0.4); r.append(('la tecla del párrafo no hace nada', not vivo(pg), vivo(pg)))
    return r

run(cases(globals()))
