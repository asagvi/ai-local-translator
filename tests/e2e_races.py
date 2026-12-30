# Carreras y páginas que cambian solas: respuestas tarde, otro idioma a mitad de camino, SPA, Shadow DOM.
import time
from lab import cases, run, wait
P = '<p id="a">The quick brown fox jumps over the lazy dog.</p>'
txt = lambda pg, id='a': pg.evaluate('(i) => document.getElementById(i)?.textContent', id)

def idioma_nuevo_respuesta_vieja(lab):
    pg = lab.open('late', P); m = lab.mock
    es, fr = m.hold('ES'), m.hold('FR')
    lab.send(pg, 'translate'); wait(lambda: m.asked('ES'))
    pop = lab.popup(pg); pop.select_option('#lang', 'Français'); wait(lambda: m.asked('FR'))
    m.release(es); time.sleep(0.8); m.release(fr); time.sleep(1)
    return [('queda en el idioma nuevo', txt(pg).startswith('FR:'), txt(pg))]

def idioma_nuevo_error_viejo(lab):
    pg = lab.open('late401', P); m = lab.mock
    es = m.hold('ES'); m.fail('ES', 'quick', 401, '{"error":{"message":"bad key"}}')
    lab.send(pg, 'translate'); wait(lambda: m.asked('ES'))
    pop = lab.popup(pg); pop.select_option('#lang', 'Français'); time.sleep(1)
    m.release(es); time.sleep(1)
    st = lab.send(pg, 'status')
    return [('el error de la tanda vieja no frena la nueva', not st['error'] and txt(pg).startswith('FR:'), [st['error'], txt(pg)])]

def pestana_vieja_toma_el_idioma_al_retraducir(lab):
    b = lab.open('rel', P); lab.send(b, 'translate'); wait(lambda: txt(b).startswith('ES:'))
    a = lab.open('rel2', P); pop = lab.popup(a); pop.select_option('#lang', 'Français'); time.sleep(0.5)
    lab.send(b, 'original'); o = txt(b); lab.send(b, 'translate'); ok = wait(lambda: txt(b).startswith('FR:'))
    return [('al volver a traducir usa el idioma nuevo', o.startswith('The') and ok, [o, txt(b)])]

def reemplazo_total_y_original(lab):
    pg = lab.open('swap2', '<p id="a">SWAP the <a href="#1">red car</a> with <strong>blue bike</strong> now</p>')
    lab.send(pg, 'translate'); wait(lambda: txt(pg).startswith('ES:')); pg.evaluate('document.getElementById("a").textContent = "Totally new sentence here."'); lab.send(pg, 'original'); time.sleep(0.4)
    return [('no agrega la frase vieja a la que puso la página', txt(pg) == 'Totally new sentence here.', txt(pg))]

def texto_que_se_queda_quieto(lab):
    pg = lab.open('quiet', '<p id="a">Loading step 0 of the process</p><script>let i=0;const t=setInterval(()=>{document.getElementById("a").textContent="Loading step "+(++i)+" of the process";if(i>8)clearInterval(t)},400)</script>')
    lab.send(pg, 'translate'); ok = wait(lambda: txt(pg).startswith('ES:LOADING STEP 9'), 14)
    return [('lo que dejó de cambiar se traduce', ok, txt(pg))]

def mathjax(lab):
    pg = lab.open('arxiv', '<h1 id="a" class="title mathjax">Attention is all you need</h1><p id="b">The value <span class="MathJax">alpha beta</span> is small here.</p>')
    lab.send(pg, 'translate'); time.sleep(1.2)
    return [('la clase mathjax de arXiv no es código', txt(pg).startswith('ES:'), txt(pg)), ('una fórmula de MathJax queda igual', 'alpha beta' in txt(pg, 'b') and txt(pg, 'b').startswith('ES:'), txt(pg, 'b'))]

def original_a_mitad(lab):
    pg = lab.open('mid', P); m = lab.mock; h = m.hold('ES')
    lab.send(pg, 'translate'); wait(lambda: m.asked('ES')); lab.send(pg, 'original'); m.release(h); time.sleep(0.8)
    a = txt(pg); lab.send(pg, 'translate'); time.sleep(0.8)
    return [('sigue en el original', a.startswith('The quick'), a), ('al volver, está traducida', txt(pg).startswith('ES:'), txt(pg))]

def alternar_rapido(lab):
    pg = lab.open('fast', P + '<p id="b">Read <a href="#">the docs</a> and <b>run</b> it.</p>'); before = pg.evaluate('document.body.innerHTML')
    for _ in range(15): lab.send(pg, 'toggle')
    time.sleep(1.5); a = [txt(pg), txt(pg, 'b')]; lab.send(pg, 'original'); time.sleep(0.4)
    after = pg.evaluate('document.body.innerHTML')
    return [('impar: traducida', all(t.startswith('ES:') for t in a), a), ('original idéntico', after == before, after)]

def etiqueta_cambiada_por_la_pagina(lab):
    pg = lab.open('aria', '<button id="b" aria-label="Play current track">▶</button>' + P)
    lab.send(pg, 'translate'); wait(lambda: pg.get_attribute('#b', 'aria-label').startswith('ES:'))
    pg.evaluate('document.getElementById("b").setAttribute("aria-label", "Pause current track")'); time.sleep(0.8)
    lab.send(pg, 'original'); v = pg.get_attribute('#b', 'aria-label')
    return [('Ver original no pisa el aria-label nuevo', v == 'Pause current track', v)]

def otra_pestana_cambia_idioma(lab):
    b = lab.open('tabb', P + '<div style="height:4000px"></div><p id="z">The far paragraph waits at the bottom.</p>')
    a = lab.open('taba', '<p>Another page here to control.</p>')
    lab.send(b, 'translate'); wait(lambda: txt(b).startswith('ES:'))
    pop = lab.popup(a); pop.select_option('#lang', 'Français'); time.sleep(0.6)
    b.bring_to_front(); b.evaluate('scrollTo(0, 99999)'); time.sleep(1.5)
    t = [txt(b)[:12], txt(b, 'z')[:12]]
    return [('una página no mezcla idiomas', t[0][:3] == t[1][:3], t)]

LONG = 'This article talks about the river and the village in great detail for every reader. ' * 8
def spa_solo_articulo(lab):
    lab.settings(articleOnly=True)
    pg = lab.open('spa', f'<nav id="n">Main menu here</nav><div id="root"><article id="a1">{LONG}</article></div>')
    lab.send(pg, 'translate'); wait(lambda: txt(pg, 'a1').startswith('ES:'))
    pg.evaluate('''(t) => { history.pushState({}, '', '/spa2'); const d = document.createElement('div'); d.innerHTML = '<article id="a2">Second story. ' + t + '</article>';
      document.getElementById('root').replaceChildren(d); }''', LONG)
    time.sleep(2); t = txt(pg, 'a2')
    return [('el artículo nuevo se traduce', t.startswith('ES:'), t[:40])]

def reordenado_y_la_pagina_cambia(lab):
    pg = lab.open('swap', '<p id="a">SWAP the <a href="#1">red car</a> with <strong>blue bike</strong> now</p>'); m = lab.mock
    before = pg.evaluate('document.getElementById("a").innerHTML')
    lab.send(pg, 'translate'); wait(lambda: txt(pg).startswith('ES:')); time.sleep(0.3)
    lab.send(pg, 'original'); same = pg.evaluate('document.getElementById("a").innerHTML')
    lab.send(pg, 'translate'); time.sleep(0.5); m.log.clear()
    pg.evaluate('''() => { const n = [...document.getElementById('a').childNodes].find((n) => n.nodeType === 3 && n.nodeValue.trim()); n.nodeValue = 'Delivery was rescheduled '; }''')
    time.sleep(1.5); sent = [e['text'] for e in m.log if e['kind'] == 'tr']
    lab.send(pg, 'original'); t = txt(pg)
    return [('ida y vuelta idéntica', same == before, same), ('no se manda texto ya traducido', not any('RED CAR' in s for s in sent), sent),
            ('Ver original conserva lo que cambió la página', 'rescheduled' in t, t)]

def texto_cambia_en_vuelo(lab):
    pg = lab.open('fly', P); m = lab.mock; h = m.hold('ES', 'quick')
    lab.send(pg, 'translate'); wait(lambda: m.asked('ES'))
    pg.evaluate('document.getElementById("a").firstChild.nodeValue = "A totally different sentence arrives."'); time.sleep(0.8)
    m.release(h); time.sleep(1.2)
    return [('se traduce el texto nuevo', txt(pg).startswith('ES:A TOTALLY'), txt(pg))]

def contador_en_vivo(lab):
    pg = lab.open('live', '<p id="a">Updated 0 seconds ago</p><script>let i=0;setInterval(()=>{document.getElementById("a").firstChild.nodeValue="Updated "+(++i)+" seconds ago"},700)</script>')
    lab.send(pg, 'translate'); time.sleep(1); lab.mock.log.clear(); time.sleep(6)
    n = len(lab.mock.asked('ES'))
    return [('un contador no gasta una consulta por segundo (máx. 3 en 6 s)', n <= 3, f'{n} consultas en 6 s')]

def shadow_contents(lab):
    pg = lab.open('sc', '<x-a id="h" style="display:block"></x-a><script>customElements.define("x-a", class extends HTMLElement{constructor(){super();this.attachShadow({mode:"open"}).innerHTML="<div id=c style=display:contents>Contents paragraph inside the shadow.</div><p id=d>Normal paragraph inside the shadow.</p>"}})</script>')
    lab.send(pg, 'translate'); time.sleep(1.5)
    t = pg.evaluate('[...document.getElementById("h").shadowRoot.children].map((e) => e.textContent)')
    return [('display:contents dentro de un shadow root', 'CONTENTS PARAGRAPH' in t[0], t), ('el resto', t[1].startswith('ES:'), t)]

def shadow_texto_directo(lab):
    pg = lab.open('sd', '<x-b id="h" style="display:block"></x-b><script>customElements.define("x-b", class extends HTMLElement{constructor(){super();this.attachShadow({mode:"open"}).append("Direct text inside the root.")}})</script>')
    lab.send(pg, 'translate'); time.sleep(1.2); g = 'document.getElementById("h").shadowRoot.textContent'
    a = pg.evaluate(g); pg.evaluate('document.getElementById("h").shadowRoot.firstChild.nodeValue = "Changed direct text in the root."'); time.sleep(1.5); b = pg.evaluate(g)
    return [('se traduce', a.startswith('ES:'), a), ('y cuando cambia', b.startswith('ES:CHANGED'), b)]

def tecla_sobre_codigo(lab):
    pg = lab.open('hov', '<div id="a" style="padding:20px">https://example.com/path</div>')
    pg.mouse.move(60, 35); pg.keyboard.press('Control'); time.sleep(0.8); st = lab.send(pg, 'status')
    return [('sin nada que traducir, la página no figura como traducida', st['mode'] == 'off', st['mode'])]

def csp_estricta(lab):
    csp = {'Content-Security-Policy': "default-src 'none'; require-trusted-types-for 'script'; trusted-types 'none'"}
    pg = lab.open('csp', '<p id="a">The strict page is translated as well.</p>', headers=csp)
    lab.send(pg, 'translate'); time.sleep(1.2)
    badge = lab.el(pg, 'pill', 'function(){return getComputedStyle(this).position}')
    lab.select(pg, '#a'); lab.send(pg, 'selection', text=''); lab.card_done(pg)
    return [('se traduce', txt(pg).startswith('ES:'), txt(pg)), ('indicador con estilos', badge == 'fixed', badge),
            ('tarjeta con estilos', lab.el(pg, 'tarjeta', 'function(){return getComputedStyle(this).position}') == 'fixed', 0)]

def bilingue_en_flex(lab):
    lab.settings(bilingual=True)
    pg = lab.open('flex', '<ul style="list-style:none;padding:0;width:600px"><li id="a" style="display:flex">The flexible item has several words here.</li></ul>')
    lab.send(pg, 'translate'); time.sleep(1.2)
    r = pg.evaluate('''() => { const li = document.getElementById('a'); const b = li.querySelector('.ait-bilingue'); if (!b) return null; const o = document.createRange(); o.selectNode(document.createTreeWalker(li, 4).nextNode());
      const x = o.getBoundingClientRect(), y = b.getBoundingClientRect(); return [x.bottom, y.top, x.right, y.left]; }''')
    return [('la traducción va debajo, no al costado', bool(r) and r[1] >= r[0] - 2, r)]

def indicador_botones(lab):
    pg = lab.open('badge', P); lab.send(pg, 'translate'); wait(lambda: txt(pg).startswith('ES:'))
    lab.click(pg, 'tg'); time.sleep(0.3); a = txt(pg); lab.click(pg, 'tg'); time.sleep(0.5); b = txt(pg)
    lab.click(pg, 'x'); time.sleep(0.2); gone = lab.el(pg, 'pill') is None; lab.send(pg, 'toggle'); back = lab.el(pg, 'pill') is not None
    return [('botón: original y traducción', a.startswith('The') and b.startswith('ES:'), [a, b]), ('✕ lo oculta y el atajo lo trae', gone and back, [gone, back])]

run(cases(globals()))
