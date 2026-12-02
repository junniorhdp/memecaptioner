# MemeCaptioner

Herramienta web local: subes un .mp4 → FFmpeg extrae 5 frames equidistantes → un modelo con visión devuelve 6 captions tipo meme en español.

![MemeCaptioner: video a la izquierda y 6 captions generadas con el tono Caótico a la derecha](screenshots/02-escritorio-tarjetas.jpg)

Más capturas en [`screenshots/`](screenshots/) (estado vacío, vista móvil y editor de video).

### Crear un meme desde cero

Debajo de la zona de subida, «o crea un meme desde cero en el editor» abre el editor sin captions sobre una base a elegir:

- **Lienzo negro** o **Lienzo blanco**: fondo de color liso (se puede cambiar entre negro y blanco en el editor).
- **Mi clip o imagen**: un `.mp4` o una imagen (PNG, JPG, WebP, GIF) como base; se mueve y se hace zoom igual que un video subido.

El lienzo y la imagen duran 5 s por defecto y la duración se cambia en el editor (1–60 s). Encima se añaden textos y superposiciones como en el flujo normal. El proyecto no se guarda: al cerrar el editor (pide pulsar cerrar dos veces si hay capas) se borra del servidor. El video de la pantalla principal no se ve afectado.

### Editor de video (exportar para TikTok / Instagram)

Cada caption tiene un botón **«Usar en video»** que abre un editor estilo CapCut hecho con [Konva.js](https://konvajs.org/) (por CDN, sin build):

- **Lienzo** 9:16 (1080×1920), 4:5 (1080×1350) o 1:1 (1080×1080) con el video de fondo: se mueve arrastrando y se hace zoom con la rueda, pellizcando o con el slider. Las zonas vacías se rellenan con el video difuminado (o en negro).
- **Capas de texto** («+ Texto»): seleccionar, arrastrar, redimensionar desde las esquinas, rotar con el asa y doble clic para editar el texto in situ (respeta los saltos de línea). Guías magnéticas moradas al centro y a los márgenes.
- **Estilo** de la capa seleccionada: fuente (Anton, Inter, Bricolage Grotesque, Caveat manuscrita, Pixelify Sans pixel), tamaño, color, borde, caja de fondo (color, opacidad, radio, relleno), sombra, opacidad y alineación.
- **Presets**: Clásico meme, Banda TikTok (crea la franja blanca como capa de fondo y mueve el video debajo) y Subtítulo.
- **Superposiciones** («Superposición»): imágenes (PNG, JPG, WebP; los GIF se usan como imagen fija) y videos (MP4, WebM, MOV) encima del video principal. Se mueven, escalan desde las esquinas manteniendo la proporción, giran y tienen opacidad y tiempos como cualquier capa. Las imágenes se exportan como PNG igual que el texto; los videos se suben al servidor al añadirlos (`/overlays`) y FFmpeg los compone: empiezan en el inicio de su capa, se repiten en bucle y van sin sonido.
- **Capas**: seleccionar, subir/bajar, duplicar, ocultar y borrar.
- **Línea de tiempo**: una barra por capa bajo el lienzo. Arrastra la barra para moverla en el tiempo y estira sus bordes para elegir cuándo aparece y desaparece (se engancha al cabezal, al inicio/final y a los bordes de otras capas). Clic o arrastre en la regla para mover el cabezal. En el panel, «Tiempo» permite escribir los segundos, usar «Aquí» (posición actual) o volver a «Todo el video». La vista previa solo muestra cada capa en su tramo, igual que el MP4.
- **Teclado**: Ctrl+Z / Ctrl+Shift+Z (deshacer/rehacer), Supr (borrar capa), flechas (mover 1 px; Shift = 10 px), Ctrl+D (duplicar), `[` / `]` (la capa aparece / desaparece en la posición actual), Esc. Con la regla enfocada, flechas = ±0,1 s (Shift = ±1 s), Inicio/Fin.
- **Zona segura TikTok**: sombrea lo que tapa la app en 9:16. Los valores están en un solo lugar: `TIKTOK_SAFE` en `frontend/editor.js`.
- **Móvil**: el lienzo ocupa el ancho y el panel es una hoja inferior deslizable; gestos con dos dedos para escalar/rotar.
- **Exportar**: cada capa visible se rasteriza como PNG transparente del tamaño final con el mismo Konva de la vista previa (lo que ves = lo que se exporta) y se envía con el estado del editor a `/render`. Cancelar mata el proceso de FFmpeg en el servidor. No gasta peticiones de Gemini.

El estado del editor es un JSON: `{format, background, video: {x, y, scale}, layers: [{id, type, text, x, y, rotation, width, fontFamily, fontSize, fill, stroke, strokeWidth, bg, bgRadius, bgPadding, shadow, opacity, align, start, end, …}]}`. `type` es `text`, `rect` (franja), `image` o `video`; en `image`/`video`, `x`/`y` son el centro y llevan `width`/`height` (y `overlayId` en los videos). `start`/`end` (segundos) dicen cuándo se ve la capa; `null` = desde el inicio / hasta el final. El backend los aplica con `enable='between(t,start,end)'`.

![Editor de video: dos capas de texto, zona segura de TikTok y panel de estilo](screenshots/05-editor-capas-zona-segura.png)

Proveedores de visión (variable `PROVIDER` en `.env`):

| `PROVIDER` | Qué necesita | Modelo por defecto |
|---|---|---|
| `gemini` (por defecto) | `GEMINI_API_KEY` (gratis en https://aistudio.google.com/apikey) | `GEMINI_MODEL=gemini-3.5-flash-lite`, respaldo ante 503: `GEMINI_FALLBACK_MODEL=gemini-2.5-flash` (otra generación, para que no se sature a la vez que el principal) |
| `ollama` | Ollama corriendo en local + `ollama pull <modelo>` con visión | `OLLAMA_MODEL=qwen2.5vl:7b`, `OLLAMA_URL=http://localhost:11434` |
| `anthropic` | `ANTHROPIC_API_KEY` | `VISION_MODEL=claude-sonnet-5-5` |

El nivel gratuito de Gemini tiene un límite de peticiones bajo: si se agota, la API responde 429 con *"Llegaste al límite gratuito de Gemini, espera un momento o intenta mañana"*.

## Estructura

```
memecaptioner/
├── .env.example
├── .gitignore
├── README.md
├── backend/
│   ├── requirements.txt
│   └── app/
│       ├── main.py            # crea la app, monta /api, /media y el frontend
│       ├── config.py          # Settings desde .env
│       ├── schemas.py         # modelos Pydantic (Tone, Angle, Caption...)
│       ├── storage.py         # disco: data/videos, data/frames y data/renders, ids, límites
│       ├── api/
│       │   └── routes.py      # endpoints (solo orquestan)
│       └── services/
│           ├── video.py       # ffprobe + ffmpeg (frames)
│           ├── render.py      # ffmpeg: fondo, video con posición/zoom, capas PNG y videos superpuestos (con tiempos)
│           ├── project.py     # proyectos desde cero: video base de color o de imagen
│           ├── captioner.py   # prompt, plan de ángulos y validación
│           ├── tones.py       # tonos, ángulos y reparto de captions
│           └── providers/     # un archivo por proveedor de visión
│               ├── __init__.py    # get_provider() según PROVIDER
│               ├── base.py        # interfaz Provider + JSON schema de salida
│               ├── gemini.py      # google-genai, salida JSON con response_schema
│               ├── ollama.py      # HTTP a /api/chat con "format"
│               └── anthropic.py   # Claude con tool use forzado
├── frontend/                  # sin build: Tailwind por CDN + JS vanilla
│   ├── index.html
│   ├── styles.css             # tema oscuro, animaciones, componentes
│   ├── app.js                 # interfaz: subida, tonos, captions y atajos
│   └── editor.js              # editor de video (Konva): capas, estilos, historial, exportación
├── screenshots/               # capturas para el README
└── data/
    ├── videos/                # <id>.mp4 (+ <id>.project.json y <id>_src.<ext> en proyectos desde cero)
    ├── frames/                # <id>/frame_01.jpg ...
    ├── overlays/              # <id>/<overlay_id>.mp4|webm|mov (videos superpuestos; se borran con el video)
    └── renders/               # videos exportados (se borran solos tras 1 hora)
```

## Arrancar

Requisitos: Python 3.11+ y FFmpeg en el PATH (`ffmpeg -version`).

```bash
cp .env.example .env          # y pon tu GEMINI_API_KEY (o cambia PROVIDER)
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --reload-dir app
```

`--reload-dir app` hace que solo se vigile el código: sin él, el reloader vigila también `.venv/` (reinicios sin motivo) y en carpetas de OneDrive puede no detectar los cambios. Si cambias el `.env`, reinicia a mano.

Abre http://127.0.0.1:8000/docs para probar la API.

## API

| Método | Ruta | Qué hace |
|---|---|---|
| GET | `/api/health` | Estado, `provider`, `model` y si el proveedor tiene API key |
| GET | `/api/tones` | Lista de tonos para el selector |
| POST | `/api/videos` | `multipart` con `file` (.mp4). Guarda, extrae frames. Devuelve `video_id`, `video_url`, `duration_s`, `frame_urls` |
| POST | `/api/videos/{id}/captions` | Body `{"tone": "mixto\|panas\|cotidiano\|absurdo\|negro\|shitpost\|caotico", "extra_context": "opcional"}`. Devuelve `model` (el que respondió), `scene_summary` + 6 `captions` `{id, angle, text}`. Llamarlo otra vez = regenerar (reutiliza los frames) |
| POST | `/api/projects` | JSON `{"base": "color", "duration_s": 5}` (1–60). Crea un proyecto desde cero: un video base que solo da la duración (el color lo pone el render). Devuelve `video_id`, `video_url`, `duration_s`, `base` |
| POST | `/api/projects/image` | `multipart` con `file` (PNG, JPG, WebP o GIF) y `duration_s`. La imagen se convierte en el video base del proyecto. Misma respuesta |
| POST | `/api/projects/{id}/duration` | JSON `{"duration_s": 8}`. Regenera el video base de un proyecto de color o imagen (mismo `video_id`; 409 si es un clip) |
| POST | `/api/videos/{id}/overlays` | `multipart` con `file` (.mp4, .webm o .mov). Guarda un video para superponerlo. Devuelve `overlay_id`, `duration_s`, `width`, `height` |
| POST | `/api/videos/{id}/render` | `multipart`: `spec` (JSON `{format: "9x16\|4x5\|1x1", background: "blur\|black\|white", video: {x, y, scale}, show_video, layers: [...]}`; `show_video: false` = lienzo de color liso sin dibujar el video base) y `layers` (un PNG transparente de W×H por cada capa `type: "png"`, en el mismo orden; máx. 8 MB cada uno). Cada capa (0 a 20): `{id, type: "png"\|"video", start, end}`; `type` por defecto `png`. Las de video añaden `overlay_id`, `x`, `y` (centro en px), `width`, `height`, `rotation` (grados, horario) y `opacity` (0–1). `video.x/y` = centro del video en px del lienzo; `scale` = relativa al encaje completo (0.1–5). Devuelve el `.mp4` como descarga. Si el cliente cancela, FFmpeg se mata |
| DELETE | `/api/videos/{id}` | Borra video, frames y sus renders |

Ángulos (`angle` de cada caption): `panas` (se muestra como «Amigos»), `cotidiano`, `absurdo`, `negro` y `shitpost`.

| Tono | Reparto de las 6 captions |
|---|---|
| `mixto` | 2 panas, 2 cotidiano, 2 absurdo |
| `caotico` | 2 absurdo, 2 negro, 2 shitpost |
| `panas`, `cotidiano`, `absurdo`, `negro`, `shitpost` | las 6 de ese ángulo |

En todos los tonos salvo `negro` y `shitpost` se pide al menos 1 POV y 1 diálogo.

Errores: 415 (no es .mp4; en render, una capa no es PNG), 413 (muy pesado), 422 (FFmpeg / duración en la subida; en captions, Gemini bloqueó la respuesta por sus filtros; en render, `spec` no válido, nº de capas distinto del de `spec` o PNG de otro tamaño), 404, 429 (límite gratuito de Gemini agotado), 500 (FFmpeg no pudo renderizar), 502 (falló el proveedor de visión), 503 (Gemini saturado: el principal y el de respaldo). Todos con `{"detail": "mensaje en español"}`.
