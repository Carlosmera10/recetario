#!/usr/bin/env python3
"""Comprueba que la política de seguridad (CSP) y el nuevo guardado del token no rompen nada.

Uso:  python3 pruebas/funciones-con-csp.py

Con un GitHub simulado (sin Internet):
  - Activar la sincronización desde Ajustes, subir los datos y las fotos cifradas y, tras recargar,
    seguir sincronizando con el token guardado fuera de localStorage. Desactivar borra el token.
  - Un segundo dispositivo con el mismo token y contraseña recibe las recetas y la foto.
  - Fotos: se guardan y se ven (miniaturas blob:) sin violar la CSP.
  - Open Food Facts simulado: la búsqueda funciona con la CSP.
  - Sin conexión: con el service worker, la app abre y muestra las recetas.
"""
import base64, functools, http.server, json, os, pathlib, re, socket, sys, threading, time

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CHROME = os.environ.get('CHROME') or next((str(p) for p in pathlib.Path('/opt/pw-browsers').glob('chromium-*/chrome-linux64/chrome')), None)
fallos, ok = [], 0
def check(c, t):
    global ok
    if c: ok += 1
    else: fallos.append(t); print('  FALLO:', t)

s = socket.socket(); s.bind(('127.0.0.1', 0)); PORT = s.getsockname()[1]; s.close()
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
# Como en GitHub Pages: la app en /recetario/ y otra app del dominio en /otra-app/
import tempfile
WEB = pathlib.Path(tempfile.mkdtemp()); (WEB / 'recetario').symlink_to(RAIZ)
(WEB / 'otra-app').mkdir(); (WEB / 'otra-app' / 'index.html').write_text('<!doctype html><p>otra app</p>')
srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Q, directory=str(WEB)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{PORT}/recetario/index.html'
TOKEN, PASS = 'github_pat_SIMULADO_0000000000000000', 'contraseña-larga-1'

# ---------- GitHub simulado ----------
gists, auth_vistos = {}, []
CORS = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': 'Authorization, Content-Type, Accept', 'Access-Control-Allow-Methods': 'GET, POST, PATCH, OPTIONS'}
def gh(route):
    rq = route.request
    if rq.method == 'OPTIONS': return route.fulfill(status=204, headers=CORS)
    auth_vistos.append(rq.headers.get('authorization', ''))
    if rq.headers.get('authorization') != 'Bearer ' + TOKEN: return route.fulfill(status=401, headers=CORS, body='{}')
    path = rq.url.split('api.github.com', 1)[1].split('?')[0]
    def meta(g, full):
        return {'id': g['id'], 'created_at': g['created_at'], 'description': g['description'],
                'files': {n: ({'content': c, 'truncated': False} if full else {'raw_url': f'https://gist.githubusercontent.com/x/{g["id"]}/raw/{n}'}) for n, c in g['files'].items()}}
    if path == '/gists' and rq.method == 'GET':
        return route.fulfill(status=200, headers=CORS, content_type='application/json', body=json.dumps([meta(g, False) for g in gists.values()]))
    if path == '/gists' and rq.method == 'POST':
        b = json.loads(rq.post_data); gid = 'g%d' % (len(gists) + 1)
        gists[gid] = {'id': gid, 'created_at': '2026-01-0%dT00:00:00Z' % (len(gists) + 1), 'description': b.get('description', ''), 'files': {n: f['content'] for n, f in b['files'].items()}}
        return route.fulfill(status=201, headers=CORS, content_type='application/json', body=json.dumps(meta(gists[gid], True)))
    m = re.match(r'/gists/([^/]+)$', path)
    if m and m.group(1) in gists:
        g = gists[m.group(1)]
        if rq.method == 'PATCH':
            for n, f in json.loads(rq.post_data)['files'].items():
                if f is None: g['files'].pop(n, None)
                else: g['files'][n] = f['content']
        return route.fulfill(status=200, headers=CORS, content_type='application/json', body=json.dumps(meta(g, True)))
    return route.fulfill(status=404, headers=CORS, body='{}')
def raw(route):
    p = route.request.url.split('/raw/', 1); gid = p[0].rsplit('/', 1)[1]
    return route.fulfill(status=200, headers=CORS, body=gists[gid]['files'][p[1]])
def off(route):
    body = {'products': [{'product_name': 'Tomate <b>triturado</b>', 'brands': 'Marca', 'nutriments': {'energy-kcal_100g': 30, 'proteins_100g': 1.5, 'carbohydrates_100g': 4, 'fat_100g': 0.2}}]}
    return route.fulfill(status=200, headers={'Access-Control-Allow-Origin': '*'}, content_type='application/json', body=json.dumps(body))

INIT = """window.__csp=[];document.addEventListener('securitypolicyviolation',e=>window.__csp.push(e.violatedDirective+' '+e.blockedURI));"""
FOTO = r"""async () => {
  const c=document.createElement('canvas');c.width=600;c.height=400;const x=c.getContext('2d');x.fillStyle='#b5532e';x.fillRect(0,0,600,400);
  const b=await new Promise(r=>c.toBlob(r,'image/png'));return await window.__recetario.storePhoto(new File([b],'f.png',{type:'image/png'}));
}"""

from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=CHROME) if CHROME else pw.chromium.launch()
    def nuevo():
        ctx = br.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
        ctx.route('https://api.github.com/**', gh); ctx.route('https://gist.githubusercontent.com/**', raw)
        ctx.route('https://es.openfoodfacts.org/**', off); ctx.add_init_script(INIT)
        pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_function('() => window.__recetario && window.__recetario.state'); return ctx, pg, errs
    def ir(pg, v, r=None):
        pg.evaluate("([v,r])=>localStorage.setItem('recetario_v1_ui',JSON.stringify({view:v,recipeId:r}))", [v, r]); pg.reload()
        pg.wait_for_function('() => window.__recetario && window.__recetario.state'); pg.wait_for_timeout(300)

    print('Dispositivo A')
    ctx, pg, errs = nuevo()
    fid = pg.evaluate(FOTO)
    pg.evaluate("""f=>window.__recetario.setState({recipes:[{id:'r1',title:'Lentejas',photo:f,servings:2,ingredients:[{ingId:'g1',name:'Tomate',qty:200,unit:'g'}],steps:['Cocer 20 min']}]})""", fid)
    ir(pg, 'recipes'); pg.wait_for_timeout(800)
    check(pg.evaluate("[...document.querySelectorAll('img')].some(i=>i.src.startsWith('blob:')&&i.complete&&i.naturalWidth>0)"), 'La miniatura de la foto no se ve')
    ir(pg, 'recipe', 'r1'); pg.wait_for_timeout(800)
    check(pg.evaluate("[...document.querySelectorAll('.hero img')].some(i=>i.src.startsWith('blob:')&&i.naturalWidth>0)"), 'La foto grande no se ve')

    # Open Food Facts
    ir(pg, 'ingredients')
    pg.click('[data-act=ing-edit]'); pg.wait_for_timeout(300)
    if pg.query_selector('[data-act=off-open]'): pg.click('[data-act=off-open]')
    else: pg.click('[data-act=off-search]')
    pg.wait_for_selector('.off-item', timeout=5000)
    check('triturado' in pg.inner_text('.off-item') and not pg.query_selector('.off-item b'), 'Open Food Facts no funciona o su texto no se muestra como texto')
    pg.keyboard.press('Escape')

    # Activar la sincronización
    ir(pg, 'settings')
    pg.fill('#sync-token', TOKEN); pg.fill('#sync-pass', PASS); pg.fill('#sync-pass2', PASS)
    pg.click('[data-act=sync-activate]')
    pg.wait_for_function('() => window.__recetario.syncRt.status==="ok"', timeout=20000)
    check(any(SYNC := [g for g in gists.values() if 'recetario-sync.json' in g['files']]), 'No se ha creado el Gist de datos')
    check(any(n.startswith('f-') for g in gists.values() for n in g['files']), 'No se ha subido la foto cifrada')
    ls = pg.evaluate("JSON.stringify(Object.assign({},localStorage))")
    check(TOKEN not in ls and PASS not in ls, 'El token o la contraseña están en localStorage')
    todo = json.dumps(gists)
    check(TOKEN not in todo and PASS not in todo and 'Lentejas' not in todo, 'Lo subido a GitHub no va cifrado')

    # Recargar: el token sigue disponible y se usa
    n0 = len(auth_vistos); pg.reload(); pg.wait_for_function('() => window.__recetario && window.__recetario.state')
    pg.evaluate('window.__recetario.syncNow({force:true})'); pg.wait_for_timeout(500)
    check(len(auth_vistos) > n0 and all(a == 'Bearer ' + TOKEN for a in auth_vistos[n0:]), 'Tras recargar no se sincroniza con el token guardado')
    check(pg.evaluate('window.__recetario.syncRt.status') == 'ok', 'Tras recargar la sincronización da error')
    check(not pg.evaluate('window.__csp'), f'Violaciones de la CSP en A: {pg.evaluate("window.__csp")}')
    check(not errs, f'Errores de JavaScript en A: {errs[:3]}')

    print('Dispositivo B')
    ctx2, pg2, errs2 = nuevo()
    ir(pg2, 'settings')
    pg2.fill('#sync-token', TOKEN); pg2.fill('#sync-pass', PASS); pg2.fill('#sync-pass2', PASS)
    pg2.click('[data-act=sync-activate]')
    pg2.wait_for_function('() => window.__recetario.syncRt.status==="ok"', timeout=20000); pg2.wait_for_timeout(500)
    check(pg2.evaluate("window.__recetario.state.recipes.some(r=>r.title==='Lentejas')"), 'B no recibe las recetas')
    check(fid in pg2.evaluate("window.__recetario.idbKeys('photos')"), 'B no recibe la foto')
    check(not pg2.evaluate('window.__csp'), f'Violaciones de la CSP en B: {pg2.evaluate("window.__csp")}')
    check(not errs2, f'Errores de JavaScript en B: {errs2[:3]}')

    # Desactivar en A borra el token cifrado
    ir(pg, 'settings'); pg.click('[data-act=sync-off]'); pg.click('.overlay .btns .btn.danger'); pg.wait_for_timeout(500)
    pg.reload(); pg.wait_for_function('() => window.__recetario && window.__recetario.state'); pg.wait_for_timeout(300)
    check(pg.evaluate('window.__recetario.syncCfg') is None, 'Tras desactivar, la sincronización sigue activa')
    quedan = pg.evaluate("""new Promise(r=>{const q=indexedDB.open('recetario_v1_secretos');q.onsuccess=()=>{const g=q.result.transaction('kv').objectStore('kv').get('sync');g.onsuccess=()=>r(!!g.result)}})""")
    check(not quedan, 'Tras desactivar, el token cifrado sigue guardado')

    print('Sin conexión')
    ctx3 = br.new_context(viewport={'width': 361, 'height': 780}, is_mobile=True, has_touch=True)
    ctx3.add_init_script(INIT)
    pg3 = ctx3.new_page(); pg3.goto(URL); pg3.wait_for_function('() => window.__recetario && window.__recetario.state')
    pg3.evaluate("window.__recetario.setState({recipes:[{id:'r9',title:'Tortilla sin red',servings:2,steps:['Batir']}]})")
    pg3.evaluate('() => navigator.serviceWorker.ready.then(() => true)')
    pg3.reload(); pg3.wait_for_function('() => navigator.serviceWorker.controller', timeout=15000); pg3.wait_for_timeout(800)
    ctx3.set_offline(True)
    pg3.reload(); pg3.wait_for_function('() => window.__recetario && window.__recetario.state', timeout=15000); pg3.wait_for_timeout(500)
    check('Tortilla sin red' in pg3.inner_text('#main'), 'Sin conexión la app no abre o no muestra las recetas')
    check(not pg3.evaluate('window.__csp'), f'Violaciones de la CSP sin conexión: {pg3.evaluate("window.__csp")}')
    br.close()
srv.shutdown()
print(f'\n{ok} comprobaciones correctas, {len(fallos)} fallos')
sys.exit(1 if fallos else 0)
