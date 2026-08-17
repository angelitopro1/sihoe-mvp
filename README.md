# SIHOE MVP

Sistema Inteligente de Habilitación Operativa por Etapas. El MVP ejecuta
detección PPE local en tiempo real y habilita protocolos de mantenimiento y
soldadura por etapas. No usa nube, CUDA ni reconocimiento facial.

## Instalación (macOS)

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python scripts/download_models.py
```

## Ejecución

```bash
# Webcam predeterminada
python app.py

# Otra cámara, imagen o vídeo
python app.py --source 1
python app.py --source ruta/a/imagen.jpg
```

Controles:

- `M`: protocolo MANTENIMIENTO.
- `S`: protocolo SOLDADURA.
- `T`: alterna la caja de herramientas en MANTENIMIENTO.
- `W`: alterna la máscara de soldar en SOLDADURA.
- `Q` o `Esc`: salir.

`T` y `W` son verificaciones manuales claramente rotuladas como `MANUAL_MVP`;
no son detecciones de IA. Persona, casco y botas sí provienen del modelo PPE.
Por defecto deben aparecer durante 3 frames consecutivos para estabilizarse;
puede ajustarse con `--stable-frames N`.

En MANTENIMIENTO solo `T` satisface la caja de herramientas. En SOLDADURA solo
`W` satisface la máscara de soldar: el casco de construcción detectado por el
modelo PPE no sustituye este recurso.

## Escaneo facial visual y sonido

OpenCV usa su Haar Cascade integrado para dibujar un recuadro, retícula y línea
de escaneo cuando hay un rostro visible. Esta capa se identifica como
`ANALISIS FACIAL VISUAL MVP`: no reconoce identidades, no genera vectores
biométricos y no interviene en la autorización.

En macOS, `afplay` reproduce un sonido al aparecer un rostro y otro al entrar en
`AUTORIZADO`. Ambos se disparan por transición, no en cada frame. Si `afplay` no
está disponible, se usa el beep del terminal sin añadir dependencias.

## Modelo y licencia

Se usa `yolo26n_ppe.pt` del proyecto
[C-Nekopedia/SiteGuard](https://github.com/C-Nekopedia/SiteGuard), publicado
bajo MIT. El peso fue entrenado sobre Construction-PPE y sus 11 clases son:
`helmet`, `gloves`, `vest`, `boots`, `goggles`, `none`, `Person`,
`no_helmet`, `no_goggle`, `no_gloves` y `no_boots`. Ultralytics, sus modelos y
Construction-PPE se distribuyen bajo AGPL-3.0. Revisa esas condiciones antes
de cualquier uso cerrado o comercial.

El script de descarga verifica el SHA-256 del peso para asegurar una instalación
repetible. El modelo no se guarda en Git.

## Estados y eventos

El flujo usa `NO_IDENTIFICADO`, `EPP_INCOMPLETO`, `RECURSOS_INCOMPLETOS` y
`AUTORIZADO`, conservando `EPP_APROBADO` como estado de dominio intermedio. Cada
transición hacia `AUTORIZADO` registra una sola fila en `data/events.csv`.

La demo presupone una persona frente a cámara. Asociar casco y botas a cada
persona cuando existan varios trabajadores queda expresamente fuera del MVP.
Los adapters manuales de recursos podrán reemplazarse posteriormente por
detectores reales sin modificar el motor de reglas.

## Verificación

```bash
python -m unittest discover -s tests -v
python -m compileall -q app.py sihoe scripts tests
```
