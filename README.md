# Recetario

Aplicación web personal (PWA) para guardar recetas, instalable en el ordenador (Chrome) y en Android.

**Dirección:** https://carlosmera10.github.io/recetario/

## Funciones

- **Recetas** con título, categoría, etiquetas, descripción, raciones, tiempos de preparación y cocción, ingredientes, pasos, notas y enlace de origen.
- **Ingredientes estructurados**: cantidad + unidad (`g`, `kg`, `ml`, `l`, `cda`, `cdta`, `ud`) + ingrediente del catálogo. Cantidad vacía = «al gusto». Admite coma, punto y fracciones (`1/2`, `1 1/2`).
- **Catálogo de ingredientes** con sección del súper. Renombrar un ingrediente lo cambia en todas las recetas; no se puede borrar si alguna receta lo usa.
- **Ficha de receta** con selector de raciones que escala las cantidades y pasos que se tachan al tocarlos. En cada paso, los ingredientes que nombra salen resaltados y, debajo, con su cantidad escalada (se reconocen solos, en singular o plural y sin importar tildes).
- **Búsqueda** por título, ingrediente, etiqueta o categoría; filtros por categoría y etiquetas combinables; orden A-Z, más recientes o más rápidas.
- **Categorías** (con orden) y **etiquetas** editables.
- **Deshacer** en cada cambio (aviso con «Deshacer», Ctrl+Z en el ordenador).
- **Copias de seguridad**: exportar JSON, importar con «Fusionar» o «Sustituir», recordatorio periódico, exportar todas las recetas en Markdown y copiar una receta como texto.
- **Thermomix TM5**: cada receta es «Tradicional» o «Thermomix TM5». En las de Thermomix, cada paso lleva uno o varios programas (tiempo, temperatura 37-120 °C o Varoma, velocidad cuchara o 0,5-10, velocidad progresiva, giro inverso, Amasar, Turbo con veces) y accesorios (mariposa, cestillo, recipiente Varoma, sin cubilete). Se muestran como «5 min/100 °C/giro inverso/vel cuchara». Avisos de lo que la TM5 no puede hacer (más de 120 °C, más de 99 min, modos de TM6/TM7).
- **Duplicar** una receta para adaptarla (por ejemplo, de tradicional a Thermomix).
- **Pegar receta**: analiza un texto copiado (Cookidoo, blogs, notas) y abre el editor sin guardar. Reconoce título, raciones, tiempos, ingredientes (g, kg, ml, cucharadas, fracciones, «1.000 g», latas con peso), pasos con programas de Thermomix, consejos y enlace.
- **Macros**: cada ingrediente del catálogo guarda sus valores por 100 g en crudo, la densidad y el peso por unidad. La ficha calcula los macros por ración y el total, con aviso «Incompleto» y la lista de lo que falta; las tarjetas muestran las kcal por ración. Open Food Facts es una ayuda opcional para copiar los datos de productos envasados.
- **Lista de la compra**: marca recetas con el carrito de la tarjeta o desde la ficha (con las raciones elegidas). Suma los ingredientes entre recetas (500 g, 3 huevos, 3 dientes de ajo), los agrupa por sección del súper, cada una con su color e icono y plegable, y permite tachar, ocultar lo que ya tienes, añadir artículos sueltos, copiar como texto lo que falta y vaciar la lista. Las secciones del súper se editan (nombre, orden, añadir y borrar).
- **Favoritas**: estrella en la tarjeta y en la ficha, con filtro propio combinable con los demás.
- **Fotos**: desde la ficha o el editor, con la cámara o la galería. Se reducen a 1024 px; la lista carga miniaturas solo al aparecer en pantalla. Las recetas sin foto muestran una ilustración según su categoría. Van en las copias y en la sincronización.
- **Modo cocina**: un paso por pantalla en letra grande o lista completa, ingredientes siempre a mano, pantalla siempre encendida y, en Thermomix, el programa en grande. Se avanza con botones, deslizando o con las flechas, y al volver a la app sigues en el mismo paso.
- **Sincronización** entre dispositivos con Gists secretos de GitHub, cifrados con AES-GCM y una contraseña propia. Se activa en **Ajustes y avisos → Sincronización**, donde están los pasos para crear el token.
- Tema automático, claro u oscuro.

- **Plan semanal**: comida y cena de lunes a domingo, con el **menú del cole** (se importa un JSON preparado a partir del PDF del colegio). Entre semana, la comida es la de los adultos (los niños comen en el cole) y la cena, la de los niños; la comida puede quedar **igual que la cena**. Propone cenas que complementan lo que comieron según la tabla «Si hemos comido… podemos cenar», da preferencia a las **favoritas**, equilibra la semana (carne, pescado, huevo, legumbre), evita repetir, admite **sobras** y texto libre, y pasa la semana a la lista de la compra.
- **Grupos de alimento** por receta, automáticos (título e ingredientes, con mínimo por ración) o elegidos a mano.
- **«La hice hoy»**: historial de cuándo se cocinó cada receta (se apunta solo al terminar el modo cocina) y orden «Hace más que no la hago».
- **Básicos de casa**: ingredientes que nunca salen en la lista de la compra.
- **Temporizadores** en el modo cocina a partir de los tiempos de cada paso, con sonido y vibración.

## Instalación

La forma más sencilla es el botón **«Instalar app»** de la propia aplicación (abierta en Chrome):
- **Móvil:** franja verde arriba, en Recetas.
- **Ordenador:** en la barra lateral, encima de «Deshacer».
- **Los dos:** en **Ajustes y avisos → Aplicación**, que además dice si ya está instalada.

El botón solo aparece cuando Chrome permite instalarla (no si ya está instalada). Si no aparece, usa el menú de Chrome:

### Ordenador (Chrome)
1. Abre https://carlosmera10.github.io/recetario/ en Chrome.
2. Pulsa el icono de instalar a la derecha de la barra de direcciones, o el menú **⋮** (arriba a la derecha) → **«Transmitir, guardar y compartir»** → **«Instalar página como aplicación…»** (el nombre exacto puede variar según la versión de Chrome).
3. Confirma con **«Instalar»**.

### Android (Chrome)
1. Abre la dirección en **Chrome** (no en otro navegador).
2. Menú **⋮** (arriba a la derecha) → **«Instalar aplicación»** (o **«Añadir a la pantalla de inicio»** → **«Instalar»**).
3. Confirma. El icono aparece en la pantalla de inicio y abre la app a pantalla completa.

No abras `index.html` desde el disco (`file://`): no se instala ni funciona el service worker.

## Datos

- Se guardan **solo en el dispositivo**, en IndexedDB (base de datos `recetario_v1`). Las preferencias de la interfaz van en `localStorage` con la clave `recetario_v1_ui`. Cada cambio se apunta también en `recetario_v1_pending` hasta que IndexedDB confirma la escritura, para no perderlo si la app se cierra en ese instante.
- El repositorio solo contiene código, nunca datos.
- El origen `carlosmera10.github.io` se comparte con otras apps: **no uses «borrar datos del sitio»**. Para vaciar el recetario usa **Ajustes y avisos → Vaciar**.
- Para pasar recetas entre el móvil y el ordenador: activa la sincronización o exporta en uno e importa con «Fusionar» en el otro.
- Con la sincronización activa, el token y la contraseña se guardan solo en el dispositivo, **cifrados en IndexedDB** (`recetario_v1_secretos`, con una clave AES no exportable) y no en `localStorage`, que comparten todas las apps del dominio. En `recetario_v1_sync` solo quedan el id del Gist y fechas. Las versiones anteriores a la 1.9.1 los tenían en `localStorage`: al abrir la nueva se trasladan solos. En GitHub todo va cifrado: el estado en un Gist con `recetario-sync.json` y las fotos en Gists con `recetario-fotos.txt`, un archivo por foto.

## Notas técnicas

- HTML, CSS y JS vanilla en un único `index.html`, sin librerías ni compilación.
- Service worker «primero la red» (`cache: 'no-store'`), registrado con `updateViaCache: 'none'`. **Subir el número de `CACHE` en `sw.js` cada vez que se cambie ese archivo.**
- Ganchos de prueba en `window.__recetario` (`state`, `normalizeState`, `convertUnit`, `toGrams`, `parseQty`, `fmtQty`, `mergeStates`, `undo`, `parseRecipeText`, `extractPrograms`, `parseIngLine`, `fmtProgram`, `stepWarnings`, `stepIngredients`, `ingCandidates`, `fold`, `buildShoppingList`, `shoppingText`, `computeMacros`, `parseOff`, `foodGroups`, `recipeGroups`, `autoGroups`, `rankFor`, `adviceFor`, `slotContext`, `weekCounts`, `parseMenu`, `importMenu`, `stepTimes`, `timers`, `tickTimers`, `syncMerge`, `canon`, `encryptState`, `decryptEnv`, `syncNow`, `storePhoto`, `gcPhotos`, `usedPhotos`, `cookTiles`, `idbKeys`, `syncCfg` (sin token ni contraseña), `initSyncCfg`, `setSyncCfg`, `syncRt`, `setState(json)`).

## Seguridad

Todas las apps de `carlosmera10.github.io` comparten origen (localStorage, IndexedDB y caché), así que un fallo en una afecta a las demás. Reglas de esta app:

- **Todo texto que venga de fuera** (lo que escribe el usuario, copias importadas, texto pegado, menú del cole, Open Food Facts, sincronización) se muestra con `esc()`. Los identificadores se sanean en `normalizeState` (`sid`: solo letras, números y `_ . : -`) y además se escapan en los atributos.
- **Enlaces:** `safeUrl` solo deja `http`, `https` o `mailto`; si no, se muestra como texto.
- **Fotos importadas:** solo JPEG, PNG, WebP o GIF en base64 (nunca SVG).
- **CSP** en una etiqueta `<meta>`: solo los dos scripts de `index.html` (por su huella SHA-256) y conexiones solo a `api.github.com`, `gist.githubusercontent.com` y `es.openfoodfacts.org`. **Si cambias cualquier script, ejecuta `python3 herramientas/actualizar-csp.py`**; si no, el navegador lo bloqueará y la app no arrancará.
- **Marcos:** GitHub Pages no deja enviar `frame-ancestors` y en `<meta>` no funciona; por eso, si la app se abre dentro de un `<iframe>`, no lee nada guardado y solo muestra un enlace para abrirla aparte.
- **Token y contraseña de sincronización:** cifrados en IndexedDB (`recetario_v1_secretos`) con una clave AES no extraíble; nunca en `localStorage`. El token debe ser *fine-grained*, solo con «Gists: Read and write» y con caducidad.
- **Almacenamiento:** solo `localStorage` con claves `recetario_v1_…`, IndexedDB `recetario_v1` y `recetario_v1_secretos` y caché `recetario-vN`. Nunca lee ni lista lo de otras apps.
- **Service worker:** solo guarda archivos propios (mismo origen, dentro de `/recetario/`, respuestas `basic`) en su caché `recetario-vN` y solo borra cachés `recetario-…` antiguas. Sube el número de `CACHE` en `sw.js` cada vez que lo cambies.
- **Sin librerías, tipografías ni CDN de terceros.** No hay exportación a CSV o Excel.

### Pruebas automáticas

- `python3 pruebas/seguridad.py`: inyección en todas las pantallas (PC y móvil), importación maliciosa, enlaces, CSP, secretos en el repositorio y su historial, conexiones, marcos y service worker. Deja un token de Habitica falso (`habitos_v1_hab`) y una contraseña de Vacaciones falsa (en `localStorage` y en IndexedDB) y comprueba que la app no los lee ni los envía.
- `python3 pruebas/funciones-con-csp.py`: sincronización entre dos dispositivos con un GitHub simulado, fotos, Open Food Facts y uso sin conexión, con la CSP activa.
- Necesitan `pip install playwright` y Chromium. **GitHub las ejecuta solas en cada cambio** (`.github/workflows/seguridad.yml`); para lanzarlas a mano: pestaña **Actions → Pruebas de seguridad → Run workflow**.
