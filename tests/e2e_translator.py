# El Traductor del navegador de verdad: descarga con el botón de Opciones, el popup y la ventana de la tarjeta. Necesita red.
# Brave no lo trae en un perfil nuevo: se prende con la función TranslationAPI.
import time
from lab import cases, run, wait
ES = ' '.join(['Los vecinos del pueblo se reúnen cada tarde en la plaza para conversar sobre el clima y las cosechas de la temporada.'] * 4)
def parrafo_en_otro_idioma_sin_descargar(lab):
    lab.settings(provider='chrome'); pg = lab.open('t0', ''.join(f'<p>{i} {ES}</p>' for i in range(4)) + '<p id="e">The museum opens at nine in the morning and closes late on Fridays.</p>', lang='es')
    lab.send(pg, 'translate'); st = wait(lambda: (lambda s: s if s['error'] else None)(lab.send(pg, 'status')), 6) or lab.send(pg, 'status')
    return [('avisa que falta descargar el idioma', bool(st['error']) and 'null' not in pg.inner_text('body'), st)]

def descargar_en_opciones_y_traducir(lab):
    lab.settings(provider='chrome'); op = lab.options(); st = lambda: op.get_attribute('#localStatus', 'class')
    a = [op.text_content('#localStatus'), op.is_visible('#localBtn')]
    if a[1]: op.click('#localBtn'); wait(lambda: 'ok' in st() or 'error' in st(), 50)
    ok = 'ok' in st(); msg = op.text_content('#localStatus')
    pg = lab.open('t1', '<h1 id="h">Settings</h1><p id="a">Run <code>npm install</code> before you open <a href="#">the project</a>.</p>'); lab.send(pg, 'translate'); wait(lambda: lab.send(pg, 'status')['done'] >= 2, 10); t = pg.inner_text('body')
    lab.select(pg, '#a'); lab.send(pg, 'selection', text=''); card = wait(lambda: lab.shown(pg, 'tarjeta__acciones') and lab.card(pg), 10)
    again = lab.shown(pg, 'tarjeta__bajar')
    lab.send(pg, 'original'); o = pg.inner_text('body')
    mix = lab.open('t2', ''.join(f'<p>{i} {ES}</p>' for i in range(4)) + '<p id="e">The museum opens at nine in the morning and closes late on Fridays.</p>'); lab.send(mix, 'translate'); time.sleep(4); m = mix.text_content('#e')
    solo = lab.open('t3', '<p id="e">The museum opens at nine in the morning and closes late on Fridays.</p>', lang='es'); lab.send(solo, 'translate'); time.sleep(3); s = solo.text_content('#e')
    return [('se descarga con el botón', ok, [a, msg]), ('traduce y respeta el código', 'npm install' in t and 'Run' not in t and 'Settings' not in t, t), ('tarjeta', bool(card), card), ('lo ya traducido no pide bajar otro idioma', bool(card) and not again and 'no traduce' not in card, card), ('vuelve al original', 'Run npm install' in o, o),
            ('un párrafo en inglés solo se traduce', 'museo' in s, s), ('el mismo párrafo entre otros en español también', 'museo' in m, m)]

def popup_descarga_otro_idioma(lab):
    lab.settings(provider='chrome', targetLang='Français'); pg = lab.open('t4', '<p id="a">The museum opens at nine in the morning.</p>'); pop = lab.popup(pg); time.sleep(0.5); v = pop.is_visible('#dl')
    if v: pop.click('#dlBtn'); wait(lambda: not pop.is_visible('#dl') or 'error' in pop.get_attribute('#dlText', 'class'), 40)
    m = pop.text_content('#dlText'); wait(lambda: 'mus' in pg.text_content('#a').lower() and 'The' not in pg.text_content('#a'), 6)
    return [('ofrece descargar y traduce al terminar', v and 'musée' in pg.text_content('#a').lower(), [v, m, pg.text_content('#a')])]

run(cases(globals()), ['--enable-features=TranslationAPI'] if __import__('os').environ.get('AIT_BROWSER') == 'brave' else [])
