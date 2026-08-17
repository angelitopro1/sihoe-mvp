"""SIHOE phase 1: local PPE detection with an OpenCV interface."""

from __future__ import annotations

import argparse
import sys
import time
from collections import deque
from pathlib import Path

import cv2

from sihoe.rules.authorization_engine import AuthorizationEngine
from sihoe.vision.ppe_detector import PPEDetector


ROOT = Path(__file__).resolve().parent


def parse_source(value: str) -> int | str:
    return int(value) if value.isdigit() else value


def draw_panel(frame, status, protocol: str, fps: float):
    height, width = frame.shape[:2]
    panel_width = min(410, max(330, width // 3))
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (panel_width, height), (16, 24, 38), -1)
    cv2.addWeighted(overlay, 0.92, frame, 0.08, 0, frame)

    cv2.putText(frame, "SIHOE", (24, 46), cv2.FONT_HERSHEY_DUPLEX, 1.2, (50, 220, 255), 2)
    cv2.putText(frame, f"PROTOCOLO: {protocol}", (24, 78), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (230, 230, 230), 1)
    cv2.line(frame, (24, 94), (panel_width - 24, 94), (90, 105, 125), 1)

    labels = (("Persona", status.person), ("Casco", status.helmet), ("Calzado", status.boots))
    for index, (label, value) in enumerate(labels):
        y = 135 + index * 42
        text = "N.D." if value is None else ("OK" if value else "X")
        color = (160, 170, 180) if value is None else ((80, 220, 100) if value else (60, 80, 240))
        cv2.putText(frame, label, (24, y), cv2.FONT_HERSHEY_SIMPLEX, 0.68, (245, 245, 245), 1)
        cv2.putText(frame, text, (panel_width - 78, y), cv2.FONT_HERSHEY_SIMPLEX, 0.68, color, 2)

    cv2.putText(frame, "ESTADO", (24, 290), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (160, 175, 195), 1)
    cv2.putText(frame, status.message, (24, 325), cv2.FONT_HERSHEY_DUPLEX, 0.62, status.color, 2)
    if status.missing:
        cv2.putText(frame, f"Falta: {', '.join(status.missing)}", (24, 355), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (210, 210, 220), 1)

    cv2.putText(frame, f"FPS: {fps:.1f}  |  q/Esc: salir", (24, height - 22), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (170, 180, 195), 1)
    return frame


def open_capture(source: int | str):
    backend = cv2.CAP_AVFOUNDATION if sys.platform == "darwin" and isinstance(source, int) else cv2.CAP_ANY
    capture = cv2.VideoCapture(source, backend)
    if isinstance(source, int):
        capture.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    if not capture.isOpened():
        raise RuntimeError(f"No se pudo abrir la fuente {source!r}. Revisa cámara, ruta y permisos de macOS.")
    return capture


def main() -> int:
    parser = argparse.ArgumentParser(description="SIHOE - detección PPE local")
    parser.add_argument("--source", default="0", help="Índice de webcam, imagen o vídeo (default: 0)")
    parser.add_argument("--model", type=Path, default=ROOT / "models" / "yolo26n_ppe.pt")
    parser.add_argument("--confidence", type=float, default=0.42)
    parser.add_argument("--imgsz", type=int, default=640)
    args = parser.parse_args()

    if not args.model.exists():
        print("Modelo no encontrado. Ejecuta: python scripts/download_models.py", file=sys.stderr)
        return 2

    detector = PPEDetector(args.model, confidence=args.confidence, image_size=args.imgsz)
    engine = AuthorizationEngine(detector.available_requirements)
    source = parse_source(args.source)
    capture = open_capture(source)
    is_still_image = isinstance(source, str) and int(capture.get(cv2.CAP_PROP_FRAME_COUNT)) == 1
    protocol = "MANTENIMIENTO"
    frame_times: deque[float] = deque(maxlen=30)

    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            start = time.perf_counter()
            detections = detector.detect(frame)
            detector.draw(frame, detections)
            status = engine.evaluate_ppe(detections)
            frame_times.append(time.perf_counter() - start)
            fps = len(frame_times) / sum(frame_times) if frame_times else 0.0
            draw_panel(frame, status, protocol, fps)
            cv2.imshow("SIHOE - Habilitacion Operativa", frame)
            key = cv2.waitKey(0 if is_still_image else 1) & 0xFF
            if key in (27, ord("q")):
                break
            if key == ord("m"):
                protocol = "MANTENIMIENTO"
            elif key == ord("s"):
                protocol = "SOLDADURA"
    finally:
        capture.release()
        cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
