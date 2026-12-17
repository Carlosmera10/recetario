#!/usr/bin/env python3
"""Actualiza las huellas SHA-256 de los scripts en la política de seguridad (CSP) de index.html.

Uso:  python3 herramientas/actualizar-csp.py          (reescribe index.html)
      python3 herramientas/actualizar-csp.py --check  (solo comprueba; sale con error si no cuadran)

Hay que ejecutarlo cada vez que se cambie cualquier <script> de index.html: si no, el navegador
bloqueará el script modificado y la app no arrancará.
"""
import base64, hashlib, pathlib, re, sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
HTML = RAIZ / 'index.html'

def huellas(texto):
    scripts = re.findall(r'<script>(.*?)</script>', texto, flags=re.S)
    return ["'sha256-" + base64.b64encode(hashlib.sha256(s.encode('utf-8')).digest()).decode() + "'" for s in scripts]

def main():
    texto = HTML.read_text(encoding='utf-8')
    if re.search(r'<script\s+[^>]*src=', texto):
        sys.exit('Hay un <script src=...>: la CSP no lo permite. Mete el código dentro de index.html.')
    nuevas = 'script-src ' + ' '.join(huellas(texto))
    m = re.search(r"script-src [^;\"]*", texto)
    if not m:
        sys.exit('No se encuentra script-src en la CSP de index.html')
    if '--check' in sys.argv:
        if m.group(0) != nuevas:
            sys.exit('Las huellas de la CSP no cuadran: ejecuta python3 herramientas/actualizar-csp.py')
        print('CSP correcta:', nuevas)
        return
    HTML.write_text(texto.replace(m.group(0), nuevas, 1), encoding='utf-8')
    print('CSP actualizada:', nuevas)

if __name__ == '__main__':
    main()
