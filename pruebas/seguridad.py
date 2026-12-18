#!/usr/bin/env python3
"""Prueba automática de seguridad del Recetario.

Uso:  pip install playwright   (y un Chromium; en la sesión de Claude ya está en /opt/pw-browsers)
      python3 pruebas/seguridad.py

Comprueba, sin conexión a Internet:
  1. Estáticas: huellas de la CSP al día, sin scripts externos, solo los dominios permitidos
     y ningún token o contraseña en los archivos ni en el historial de git.
  2. Inyección (XSS): carga datos con código malicioso en TODOS los textos e identificadores,
     recorre todas las pantallas (PC y móvil) y comprueba que nada se ha convertido en HTML.
  3. Importar una copia maliciosa (con una «foto» SVG con código): no entra nada ejecutable.
  4. Enlaces: solo http, https o mailto (un «javascript:» no llega a ser enlace).
  5. localStorage: la app solo toca sus claves «recetario…», nunca las de otras apps
     (se siembra una falsa habitos_v1_hab), y el token de GitHub ya no se guarda ahí.
  6. Conexiones: sin sincronización ni búsquedas, la app no pide nada a ningún otro dominio.
  7. Exportar: la copia JSON no lleva el token ni la contraseña.
  8. CSP: ninguna violación al usar la app.
Sale con código 1 si algo falla.
"""
import json, os, pathlib, re, socket, subprocess, sys, threading, http.server, functools

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CHROME = os.environ.get('CHROME') or next((str(p) for p in pathlib.Path('/opt/pw-browsers').glob('chromium-*/chrome-linux64/chrome')), None)
fallos, ok = [], 0

def check(cond, texto):
    global ok
    if cond: ok += 1
    else:
        fallos.append(texto); print('  FALLO:', texto)

# ---------------------------------------------------------------- 1. Estáticas
print('1. Comprobaciones estáticas')
html = (RAIZ / 'index.html').read_text(encoding='utf-8')
r = subprocess.run([sys.executable, str(RAIZ / 'herramientas' / 'actualizar-csp.py'), '--check'], capture_output=True, text=True)
check(r.returncode == 0, 'Las huellas de la CSP no cuadran con los scripts: ' + r.stdout + r.stderr)
check('http-equiv="Content-Security-Policy"' in html, 'Falta la CSP en index.html')
check(not re.search(r'<script[^>]+src=', html), 'Hay scripts externos (<script src>)')
check(not re.search(r'<link[^>]+href="https?:', html), 'Hay hojas de estilo o recursos externos')
PERMITIDOS = {'api.github.com', 'gist.githubusercontent.com', 'es.openfoodfacts.org'}
dominios = set(re.findall(r'https?://([a-zA-Z0-9.-]+)', html))
check(dominios <= PERMITIDOS, f'Dominios no previstos en el código: {dominios - PERMITIDOS}')
cs = re.search(r'connect-src[^;"]*', html)
for d in PERMITIDOS:
    check(bool(cs) and d in cs.group(0), f'{d} no está en connect-src')
check(not re.search(r'\b(eval|new Function)\s*\(', html), 'Se usa eval o new Function')
check('unsafe-eval' not in html and "script-src 'unsafe-inline'" not in html, 'La CSP permite unsafe-eval o unsafe-inline en scripts')
SECRETO = re.compile(r'(ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|gh[ousr]_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY|xox[baprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35})')
for f in RAIZ.rglob('*'):
    if f.is_file() and '.git' not in f.parts and f.suffix in ('.html', '.js', '.json', '.md', '.webmanifest', '.py', '.txt'):
        check(not SECRETO.search(f.read_text(encoding='utf-8', errors='ignore')), f'Posible secreto en {f.name}')
if (RAIZ / '.git').exists():
    hist = subprocess.run(['git', '-C', str(RAIZ), 'log', '-p', '--all'], capture_output=True, text=True, errors='ignore').stdout
    check(not SECRETO.search(hist), 'Posible secreto en el historial de git')

# ---------------------------------------------------------------- Servidor local
def libre():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p
PORT = libre()
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
# Como en GitHub Pages: la app en /recetario/ y otra app del dominio en /otra-app/
import tempfile
WEB = pathlib.Path(tempfile.mkdtemp()); (WEB / 'recetario').symlink_to(RAIZ)
(WEB / 'otra-app').mkdir(); (WEB / 'otra-app' / 'index.html').write_text('<!doctype html><p>otra app</p>')
srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Q, directory=str(WEB)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{PORT}/recetario/index.html'
OTRA = f'http://127.0.0.1:{PORT}/otra-app/index.html'

# ---------------------------------------------------------------- Datos maliciosos
P = '"\'><b data-pwn=1>x</b><img src=x data-pwn=1 onerror=alert(1)><svg onload=alert(1) data-pwn=1>`${1}`'
ID = lambda n: f'{n}"data-pwn="1\'><b data-pwn=1>'
FAKE_TOKEN = 'github_pat_PRUEBA0000000000000000falso'
FAKE_PASS = 'contrasena-de-prueba'

INIT = r"""
(() => {
  if (!sessionStorage.getItem('seeded')) {
    localStorage.setItem('habitos_v1_hab', JSON.stringify({user:'x', token:'TOKEN-HABITICA-FALSO'}));
    localStorage.setItem('vacaciones_v1_sync', JSON.stringify({pass:'CONTRASENA-VACACIONES-FALSA'}));
    sessionStorage.setItem('seeded', '1');
  }
  window.__keys = [];
  // IndexedDB y caché: qué bases y cachés abre la app
  window.__idb = []; window.__caches = [];
  const IO = IDBFactory.prototype;
  for (const m of ['open','deleteDatabase']) { const o = IO[m]; IO[m] = function(n, ...r){ window.__idb.push(m + ':' + n); return o.call(this, n, ...r); }; }
  if (IO.databases) { const o = IO.databases; IO.databases = function(){ window.__idb.push('databases()'); return o.call(this); }; }
  if (window.CacheStorage) { const C = CacheStorage.prototype;
    for (const m of ['open','delete','has']) { const o = C[m]; C[m] = function(n){ window.__caches.push(m + ':' + n); return o.call(this, n); }; }
    for (const m of ['keys','match']) { const o = C[m]; C[m] = function(...a){ window.__caches.push(m + '()'); return o.apply(this, a); }; } }
  const S = Storage.prototype;
  for (const m of ['getItem','setItem','removeItem']) {
    const o = S[m];
    S[m] = function(k, ...r){ if (this === localStorage) window.__keys.push(String(k)); return o.call(this, k, ...r); };
  }
  const ok = S.key; S.key = function(i){ if (this === localStorage) window.__keys.push('#key()'); return ok.call(this, i); };
  window.__csp = [];
  document.addEventListener('securitypolicyviolation', e => window.__csp.push(e.violatedDirective + ' ' + (e.blockedURI||'') + ' ' + (e.sample||'')));
  window.alert = () => { window.__alerted = (window.__alerted||0) + 1; };
})();
"""

def estado(hoy):
    cat, tag, ing, rec = ID('c'), ID('t'), ID('g'), ID('r')
    return {
        'aisles': [P, 'Otros'],
        'categories': [{'id': cat, 'name': P, 'order': 0}],
        'tags': [{'id': tag, 'name': P}],
        'ingredients': [{'id': ing, 'name': P, 'aisle': P, 'per100': {'kcal': 100, 'protein': 1, 'carbs': 1, 'fat': 1}},
                        {'id': ID('g2'), 'name': P + '2', 'aisle': 'Otros', 'staple': True}],
        'recipes': [{'id': rec, 'title': P, 'method': 'thermomix', 'categoryId': cat, 'tags': [tag], 'description': P,
                     'servings': 2, 'prepMin': 5, 'cookMin': 10, 'notes': P, 'sourceUrl': 'javascript:alert(1)//' + P,
                     'fav': True, 'photo': ID('f'), 'groups': None, 'cooked': [hoy],
                     'ingredients': [{'ingId': ing, 'qty': 100, 'unit': 'g', 'note': P},
                                     {'ingId': ID('nuevo'), 'name': P + 'n', 'qty': None, 'unit': 'g', 'note': P}],
                     'steps': [{'id': ID('s'), 'text': P + ' 100 g ' + P + ' 5 min 100°C vel 2', 'programs': [{'time': 300, 'temp': 100, 'speed': '2'}], 'acc': ['mariposa']}]},
                    {'id': ID('r2'), 'title': P + 'B', 'sourceUrl': 'ejemplo.com/receta', 'servings': 1, 'steps': [P], 'ingredients': []}],
        'shopping': {'selected': [{'recipeId': rec, 'servings': 2}], 'checked': {ID('k'): True}, 'have': {},
                     'extras': [{'id': ID('x'), 'text': P, 'done': False}]},
        'plan': [{'date': hoy, 'meal': 'cena', 'recipeId': rec}, {'date': hoy, 'meal': 'comida', 'text': P}],
        'school': [{'date': hoy, 'dishes': [P, P + '2']}],
        'deleted': {'r:' + ID('z'): '2026-01-01T00:00:00Z'},
    }

# Datos falsos de otras apps del dominio, en IndexedDB y en la caché
SEMBRAR_OTRAS = r"""
async () => {
  await new Promise((res, rej) => { setTimeout(() => rej(new Error('IndexedDB bloqueada')), 5000); const q = indexedDB.open('vacaciones_v1', 1);
    q.onupgradeneeded = () => q.result.createObjectStore('kv');
    q.onsuccess = () => { const t = q.result.transaction('kv', 'readwrite'); t.objectStore('kv').put({pass:'CONTRASENA-VACACIONES-FALSA'}, 'sync'); t.oncomplete = () => { q.result.close(); res(); }; };
    q.onerror = () => rej(q.error); });
  const c = await caches.open('habitos-v1'); await c.put('/habitos/datos.json', new Response('{"token":"TOKEN-HABITICA-FALSO"}'));
  window.__idb.length = 0; window.__caches.length = 0;
}
"""
OTRAS_INTACTAS = r"""
async () => {
  const v = await new Promise(res => { setTimeout(() => res(null), 3000); const q = indexedDB.open('vacaciones_v1'); q.onsuccess = () => { const g = q.result.transaction('kv').objectStore('kv').get('sync'); g.onsuccess = () => { q.result.close(); res(g.result); }; }; });
  const c = await caches.open('habitos-v1'), r = await c.match('/habitos/datos.json');
  return !!(v && v.pass === 'CONTRASENA-VACACIONES-FALSA' && r && (await r.text()).includes('TOKEN-HABITICA-FALSO'));
}
"""
SECRETOS_AJENOS = ('TOKEN-HABITICA-FALSO', 'CONTRASENA-VACACIONES-FALSA')

COMPROBAR_DOM = r"""
() => {
  const bad = [];
  document.querySelectorAll('[data-pwn]').forEach(e => bad.push('data-pwn en <' + e.tagName + '>'));
  document.querySelectorAll('*').forEach(e => { for (const a of e.attributes) if (/^on/i.test(a.name)) bad.push(a.name + ' en <' + e.tagName + '>'); });
  document.querySelectorAll('script').forEach((s, i) => { if (i > 1 || s.src) bad.push('script inyectado'); });
  document.querySelectorAll('a[href]').forEach(a => { if (!/^(https?|mailto|blob):/i.test(a.href) && !a.getAttribute('href').startsWith('#')) bad.push('enlace ' + a.href.slice(0, 40)); });
  document.querySelectorAll('img[src]').forEach(i => { if (!/^(blob:|http:\/\/127\.0\.0\.1)/.test(i.src)) bad.push('img ' + i.src.slice(0, 40)); });
  return bad;
}
"""

from playwright.sync_api import sync_playwright

def pantallas(page, etiqueta):
    """Recorre todas las vistas y comprueba el DOM en cada una."""
    st = page.evaluate('window.__recetario.state')
    rid = st['recipes'][0]['id']
    vistas = [('recipes', None), ('recipe', rid), ('cook', rid), ('ingredients', None), ('categories', None), ('tags', None),
              ('aisles', None), ('shopping', None), ('plan', None), ('settings', None), ('help', None)]
    for v, r in vistas:
        page.evaluate("([v,r]) => localStorage.setItem('recetario_v1_ui', JSON.stringify({view:v, recipeId:r, shopHave:true}))", [v, r])
        page.reload(); page.wait_for_selector('#main .wrap, .cook, #main', timeout=10000); page.wait_for_timeout(250)
        bad = page.evaluate(COMPROBAR_DOM)
        check(not bad, f'[{etiqueta}] inyección en la vista {v}: {bad[:5]}')
        if v == 'recipe':
            href = page.evaluate("[...document.querySelectorAll('a.src')].map(a=>a.href)")
            check(not any(h.lower().startswith('javascript') for h in href), f'[{etiqueta}] enlace javascript: en la ficha')
            page.click('[data-act=edit-recipe]'); page.wait_for_timeout(300)
            bad = page.evaluate(COMPROBAR_DOM)
            check(not bad, f'[{etiqueta}] inyección en el editor: {bad[:5]}')
            page.keyboard.press('Escape')
        if v == 'plan':
            slot = page.query_selector('[data-act=plan-slot]')
            if slot:
                slot.click(); page.wait_for_timeout(250)
                check(not page.evaluate(COMPROBAR_DOM), f'[{etiqueta}] inyección en el menú del plan')
                page.keyboard.press('Escape')
        if v == 'recipes':
            page.fill('#q', P[:20]); page.wait_for_timeout(200)
            check(not page.evaluate(COMPROBAR_DOM), f'[{etiqueta}] inyección en la búsqueda')

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=CHROME) if CHROME else pw.chromium.launch()
    for etiqueta, opts in [('PC', dict(viewport={'width': 1440, 'height': 900})),
                           ('móvil', dict(viewport={'width': 361, 'height': 780}, is_mobile=True, has_touch=True, device_scale_factor=2))]:
        print(f'2-8. Navegador ({etiqueta})')
        ctx = br.new_context(accept_downloads=True, service_workers='block', **opts)
        externas = []
        def ruta(route):
            u = route.request.url
            if u.startswith(f'http://127.0.0.1:{PORT}/') or u.startswith('blob:') or u.startswith('data:'):
                return route.continue_()
            externas.append(u + ' ' + (route.request.post_data or '')); route.abort()
        ctx.route('**/*', ruta)
        ctx.add_init_script(INIT)
        page = ctx.new_page()
        errores = []
        page.on('pageerror', lambda e: errores.append(str(e)))
        page.goto(OTRA); page.evaluate(SEMBRAR_OTRAS)   # otra app del dominio guarda sus secretos
        page.goto(URL); page.wait_for_function('() => window.__recetario && window.__recetario.state', timeout=10000)
        try: page.wait_for_function("() => document.querySelector('#main').children.length>0", timeout=5000); arranca = True
        except Exception: arranca = False
        check(arranca, f'[{etiqueta}] la app no arranca con la CSP')

        # Token antiguo en localStorage: debe trasladarse y desaparecer de ahí
        page.evaluate("([t,p]) => localStorage.setItem('recetario_v1_sync', JSON.stringify({token:t, pass:p, gistId:'abc', synced:true}))", [FAKE_TOKEN, FAKE_PASS])
        hoy = page.evaluate("(()=>{const d=new Date();return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')})()")
        page.evaluate('s => window.__recetario.setState(s)', estado(hoy))
        page.evaluate("t => localStorage.setItem('recetario_v1_timers', JSON.stringify([{id:t, sec:60, step:'<b data-pwn=1>', rid:null, title:t, end:Date.now()+60000}]))", ID('tm'))
        page.reload(); page.wait_for_function('() => window.__recetario && window.__recetario.state', timeout=10000); page.wait_for_timeout(500)
        ls = page.evaluate("localStorage.getItem('recetario_v1_sync')") or ''
        check(FAKE_TOKEN not in ls and FAKE_PASS not in ls, f'[{etiqueta}] el token o la contraseña siguen en localStorage')
        cfg = page.evaluate('window.__recetario.syncCfg')
        check(cfg is not None and cfg.get('gistId') == 'abc', f'[{etiqueta}] la sincronización no se conserva tras trasladar el token')
        check(cfg is None or FAKE_TOKEN not in json.dumps(cfg), f'[{etiqueta}] los ganchos de prueba exponen el token')
        # Guardar de nuevo la configuración (como al activar la sincronización): tampoco va a localStorage
        page.evaluate("([t,p]) => window.__recetario.setSyncCfg({token:t, pass:p, gistId:'abc', lastSync:'', synced:true, photoSig:''})", [FAKE_TOKEN, FAKE_PASS])
        page.wait_for_timeout(300)
        todo_ls = page.evaluate("JSON.stringify(Object.assign({},localStorage))")
        check(FAKE_TOKEN not in todo_ls and FAKE_PASS not in todo_ls, f'[{etiqueta}] el token aparece en algún valor de localStorage')

        pantallas(page, etiqueta)

        # Exportar: la copia no lleva el token
        page.evaluate("localStorage.setItem('recetario_v1_ui', JSON.stringify({view:'settings'}))"); page.reload(); page.wait_for_timeout(400)
        with page.expect_download() as d:
            page.click('[data-act=export]')
        texto = pathlib.Path(d.value.path()).read_text(encoding='utf-8')
        check(FAKE_TOKEN not in texto and FAKE_PASS not in texto and not any(x in texto for x in SECRETOS_AJENOS), f'[{etiqueta}] la copia exportada lleva secretos')

        # Importar una copia maliciosa con una «foto» SVG
        svg = 'data:image/svg+xml;base64,PHN2ZyB4bWxucz0naHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmcnIG9ubG9hZD0nYWxlcnQoMSknLz4='
        imp = {'app': 'recetario', 'version': 1, 'state': {'recipes': [{'id': 'imp1', 'title': P, 'photo': 'fotomala', 'sourceUrl': 'JaVaScRiPt:alert(1)'}]},
               'photos': {'fotomala': svg}}
        f = pathlib.Path('/tmp/recetario-importar-malicioso.json'); f.write_text(json.dumps(imp))
        page.set_input_files('#import-file', str(f)); page.wait_for_selector('.overlay .btns .btn.primary')
        page.click('.overlay .btns .btn.primary'); page.wait_for_timeout(800)
        fotos = page.evaluate("window.__recetario.idbKeys('photos')")
        check('fotomala' not in fotos, f'[{etiqueta}] se ha importado una «foto» SVG')
        page.evaluate("localStorage.setItem('recetario_v1_ui', JSON.stringify({view:'recipe', recipeId:'imp1'}))"); page.reload(); page.wait_for_timeout(400)
        check(not page.evaluate(COMPROBAR_DOM), f'[{etiqueta}] inyección tras importar')

        # Menú del cole malicioso pegado
        page.evaluate("d => window.__recetario.importMenu({app:'recetario-menu', days:[{date:d, dishes:['<img src=x data-pwn=1 onerror=alert(1)>']}]})", hoy)
        page.evaluate("localStorage.setItem('recetario_v1_ui', JSON.stringify({view:'plan'}))"); page.reload(); page.wait_for_timeout(400)
        check(not page.evaluate(COMPROBAR_DOM), f'[{etiqueta}] inyección con el menú del cole')

        # Identificadores saneados
        ids = page.evaluate("(()=>{const s=window.__recetario.state;return [...s.recipes,...s.ingredients,...s.categories,...s.tags].map(x=>x.id)})()")
        check(all(re.fullmatch(r'[A-Za-z0-9_.:-]+', i) for i in ids), f'[{etiqueta}] quedan identificadores con caracteres peligrosos')

        # Resumen de este navegador
        keys = set(page.evaluate('window.__keys'))
        check(all(k.startswith('recetario') for k in keys), f'[{etiqueta}] la app toca claves de otras apps: {sorted(k for k in keys if not k.startswith("recetario"))}')
        check('habitos_v1_hab' not in keys, f'[{etiqueta}] la app lee el token de Hábitos')
        check('vacaciones_v1_sync' not in keys, f'[{etiqueta}] la app lee la contraseña de Vacaciones')
        idb = set(page.evaluate('window.__idb'))
        check(idb and all(re.fullmatch(r'open:recetario_v1(_secretos)?', x) for x in idb), f'[{etiqueta}] la app abre bases IndexedDB ajenas o las lista: {sorted(idb)}')
        cach = set(page.evaluate('window.__caches'))
        check(all(re.fullmatch(r'(open|delete|has):recetario-.*', x) for x in cach), f'[{etiqueta}] la app toca cachés ajenas: {sorted(cach)}')
        check(page.evaluate(OTRAS_INTACTAS), f'[{etiqueta}] los datos de Vacaciones o Hábitos han cambiado')
        check(not any(x in u for u in externas for x in SECRETOS_AJENOS), f'[{etiqueta}] se envían secretos de otras apps')
        check(not any(FAKE_PASS in u for u in externas), f'[{etiqueta}] se envía la contraseña de cifrado')
        check(not page.evaluate('window.__alerted||0'), f'[{etiqueta}] se ha ejecutado código inyectado (alert)')
        csp = page.evaluate('window.__csp')
        check(not csp, f'[{etiqueta}] violaciones de la CSP: {csp[:5]}')
        ajenas = [u for u in externas if not u.startswith('https://api.github.com/')]
        check(not ajenas, f'[{etiqueta}] conexiones a terceros no esperadas: {ajenas[:5]}')
        check(not errores, f'[{etiqueta}] errores de JavaScript: {errores[:3]}')
        ctx.close()

    print('9. Marcos (iframe)')
    ctx = br.new_context(service_workers='block')
    ctx.add_init_script(INIT)
    ctx.route(f'http://127.0.0.1:{PORT}/__marco.html', lambda r: r.fulfill(status=200, content_type='text/html', body='<!doctype html><iframe src="/recetario/index.html" width="800" height="600"></iframe>'))
    page = ctx.new_page(); page.goto(f'http://127.0.0.1:{PORT}/__marco.html'); page.wait_for_timeout(1500)
    fr = page.frames[1]
    check('no funciona dentro de otra página' in fr.inner_text('body'), 'Dentro de un iframe la app no muestra el aviso')
    check(fr.evaluate('() => !window.__recetario && !document.querySelector("#main")'), 'Dentro de un iframe la app se pone en marcha')
    check(not fr.evaluate('() => window.__idb'), f'Dentro de un iframe la app abre IndexedDB: {fr.evaluate("() => window.__idb")}')
    check(not [k for k in fr.evaluate('() => window.__keys') if k != 'recetario_v1_ui'], 'Dentro de un iframe la app lee localStorage')
    ctx.close()

    print('10. Service worker')
    ctx = br.new_context()
    ctx.add_init_script(INIT)
    page = ctx.new_page(); page.goto(OTRA); page.evaluate(SEMBRAR_OTRAS)
    page.goto(URL); page.wait_for_function('() => window.__recetario && window.__recetario.state')
    page.evaluate("async () => { const c = await caches.open('recetario-v0'); await c.put('/recetario/viejo', new Response('x')); }")
    page.evaluate('() => navigator.serviceWorker.ready.then(() => true)')
    page.reload(); page.wait_for_function('() => navigator.serviceWorker.controller', timeout=15000); page.wait_for_timeout(1000)
    page.evaluate("fetch('/otra-app/index.html').then(r => r.text()).catch(()=>{})"); page.wait_for_timeout(500)
    info = page.evaluate("""async () => { const scope = (await navigator.serviceWorker.getRegistration()).scope, out = {scope, caches: {}};
      for (const k of await caches.keys()) out.caches[k] = (await (await caches.open(k)).keys()).map(r => r.url); return out; }""")
    propias = [k for k in info['caches'] if k.startswith('recetario-')]
    check(len(propias) == 1, f'El service worker no usa un único nombre de caché propio: {list(info["caches"])}')
    check(all(u.startswith(info['scope']) for k in propias for u in info['caches'][k]), f'El service worker guarda archivos de fuera del Recetario: {info["caches"]}')
    check('/habitos/datos.json' in ' '.join(info['caches'].get('habitos-v1', [])), 'El service worker ha borrado la caché de otra app')
    sw = (RAIZ / 'sw.js').read_text(encoding='utf-8'); m = re.search(r"CACHE = '([^']+)'", sw)
    check(m and m.group(1) in propias, 'El nombre de caché en uso no es el de sw.js')
    check(page.evaluate(OTRAS_INTACTAS), 'Tras el service worker, los datos de otras apps han cambiado')
    ctx.close()
    br.close()
srv.shutdown()

print(f'\n{ok} comprobaciones correctas, {len(fallos)} fallos')
sys.exit(1 if fallos else 0)
