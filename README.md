# SIHOE MVP

Sistema Inteligente de Habilitación Operativa por Etapas. Esta primera fase
ejecuta detección PPE local en tiempo real con OpenCV y un modelo YOLO26n
preentrenado. No usa nube, CUDA ni reconocimiento facial.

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

Pulsa `q` o `Esc` para salir. Las teclas `m` y `s` cambian el protocolo
mostrado; en Fase 1 solo se evalúan persona, casco y calzado.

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

## Alcance actual

La detección de caja de herramientas y máscara de soldar, la autorización final
y el registro de eventos pertenecen a fases posteriores. La arquitectura ya
separa visión, estados, reglas y logging para incorporarlos sin falsificar
detecciones.
