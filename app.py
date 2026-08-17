"""SIHOE phase 2: staged local operational authorization."""

from __future__ import annotations

import argparse
import sys
import time
from collections import deque
from pathlib import Path

import cv2

from sihoe.logging.event_logger import AuthorizationEventLogger
from sihoe.models.states import AuthorizationState, Protocol
from sihoe.rules.authorization_engine import AuthorizationEngine, AuthorizationStatus
from sihoe.rules.resource_verifier import ManualResourceVerifier
from sihoe.vision.ppe_detector import PPEDetector
from sihoe.vision.temporal_stabilizer import ConsecutiveFrameStabilizer


ROOT = Path(__file__).resolve().parent
GREEN = (40, 210, 70)
YELLOW = (0, 190, 255)
RED = (30, 50, 230)
MUTED = (165, 175, 190)
WHITE = (242, 242, 242)


def parse_source(value: str) -> int | str:
    return int(value) if value.isdigit() else value


def draw_requirement(frame, label: str, value: bool, y: int, panel_width: int) -> None:
    cv2.putText(frame, label, (24, y), cv2.FONT_HERSHEY_SIMPLEX, 0.60, WHITE, 1)
    cv2.putText(frame, "OK" if value else "X", (panel_width - 65, y), cv2.FONT_HERSHEY_SIMPLEX, 0.62, GREEN if value else RED, 2)


def draw_section(frame, title: str, y: int) -> None:
    cv2.putText(frame, title, (24, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, MUTED, 1)


def draw_panel(frame, status: AuthorizationStatus, fps: float) -> None:
    height, width = frame.shape[:2]
    panel_width = min(500, max(390, width // 2))
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (panel_width, height), (14, 22, 35), -1)
    cv2.addWeighted(overlay, 0.94, frame, 0.06, 0, frame)

    cv2.putText(frame, "SIHOE", (24, 42), cv2.FONT_HERSHEY_DUPLEX, 1.05, (50, 220, 255), 2)
    cv2.putText(frame, "Sistema Inteligente de Habilitacion", (24, 67), cv2.FONT_HERSHEY_SIMPLEX, 0.43, WHITE, 1)
    cv2.putText(frame, "Operativa por Etapas", (24, 87), cv2.FONT_HERSHEY_SIMPLEX, 0.43, WHITE, 1)
    cv2.putText(frame, f"PROTOCOLO: {status.protocol.value}", (24, 119), cv2.FONT_HERSHEY_DUPLEX, 0.62, YELLOW, 1)

    draw_section(frame, "ETAPA 1 - PRESENCIA", 151)
    draw_requirement(frame, "Persona", status.person, 178, panel_width)
    draw_section(frame, "ETAPA 2 - EPP (VISION IA)", 212)
    draw_requirement(frame, "Casco", status.helmet, 239, panel_width)
    draw_requirement(frame, "Botas", status.boots, 269, panel_width)
    draw_section(frame, "ETAPA 3 - RECURSOS", 303)
    draw_requirement(frame, status.protocol.resource_label, status.specific_resource, 330, panel_width)
    cv2.putText(frame, "VERIFICACION MANUAL MVP", (24, 355), cv2.FONT_HERSHEY_SIMPLEX, 0.48, YELLOW, 1)
    cv2.putText(frame, f"Pulse {status.protocol.toggle_key} para alternar", (24, 378), cv2.FONT_HERSHEY_SIMPLEX, 0.47, WHITE, 1)

    draw_section(frame, "ETAPA 4 - DECISION", 416)
    decision = "AUTORIZADO" if status.state is AuthorizationState.AUTORIZADO else "BLOQUEADO"
    decision_color = GREEN if status.state is AuthorizationState.AUTORIZADO else RED
    cv2.putText(frame, decision, (24, 449), cv2.FONT_HERSHEY_DUPLEX, 0.90, decision_color, 2)
    cv2.putText(frame, status.message, (24, 482), cv2.FONT_HERSHEY_DUPLEX, 0.59, status.color, 2)
    if status.state is AuthorizationState.AUTORIZADO:
        cv2.putText(frame, f"{status.protocol.value} AUTORIZADO", (24, 511), cv2.FONT_HERSHEY_DUPLEX, 0.57, GREEN, 2)
    elif status.missing:
        cv2.putText(frame, f"Falta: {', '.join(status.missing)}", (24, 511), cv2.FONT_HERSHEY_SIMPLEX, 0.47, WHITE, 1)

    footer_y = max(550, height - 45)
    cv2.putText(frame, "M: mantenimiento | S: soldadura", (24, footer_y), cv2.FONT_HERSHEY_SIMPLEX, 0.43, MUTED, 1)
    cv2.putText(frame, f"FPS: {fps:.1f} | q/Esc: salir", (24, footer_y + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.43, MUTED, 1)


def open_capture(source: int | str):
    backend = cv2.CAP_AVFOUNDATION if sys.platform == "darwin" and isinstance(source, int) else cv2.CAP_ANY
    capture = cv2.VideoCapture(source, backend)
    if isinstance(source, int):
        capture.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    if not capture.isOpened():
        raise RuntimeError(f"No se pudo abrir la fuente {source!r}. Revisa camara, ruta y permisos de macOS.")
    return capture


def main() -> int:
    parser = argparse.ArgumentParser(description="SIHOE - habilitacion operativa local")
    parser.add_argument("--source", default="0", help="Indice de webcam, imagen o video (default: 0)")
    parser.add_argument("--model", type=Path, default=ROOT / "models" / "yolo26n_ppe.pt")
    parser.add_argument("--confidence", type=float, default=0.42)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--stable-frames", type=int, default=3, help="Frames positivos consecutivos requeridos")
    args = parser.parse_args()

    if not args.model.exists():
        print("Modelo no encontrado. Ejecuta: python scripts/download_models.py", file=sys.stderr)
        return 2

    detector = PPEDetector(args.model, confidence=args.confidence, image_size=args.imgsz)
    engine = AuthorizationEngine()
    verifier = ManualResourceVerifier()
    stabilizer = ConsecutiveFrameStabilizer(args.stable_frames)
    event_logger = AuthorizationEventLogger(ROOT / "data" / "events.csv")
    source = parse_source(args.source)
    still_frame = cv2.imread(source) if isinstance(source, str) else None
    capture = None if still_frame is not None else open_capture(source)
    protocol = Protocol.MANTENIMIENTO
    frame_times: deque[float] = deque(maxlen=30)

    try:
        while True:
            if still_frame is not None:
                frame = still_frame.copy()
            else:
                ok, frame = capture.read()
                if not ok:
                    break

            start = time.perf_counter()
            detections = detector.detect(frame)
            detector.draw(frame, detections)
            detected_labels = {item.label for item in detections}
            visual = stabilizer.update(detected_labels)
            status = engine.evaluate(protocol, visual, verifier.is_confirmed(protocol))
            event_logger.observe(status, verifier.verification_mode)
            frame_times.append(time.perf_counter() - start)
            fps = len(frame_times) / sum(frame_times) if frame_times else 0.0
            draw_panel(frame, status, fps)
            cv2.imshow("SIHOE - Habilitacion Operativa", frame)

            key = cv2.waitKey(1) & 0xFF
            if key in (27, ord("q")):
                break
            if key == ord("m"):
                protocol = Protocol.MANTENIMIENTO
            elif key == ord("s"):
                protocol = Protocol.SOLDADURA
            elif key == ord("t") and protocol is Protocol.MANTENIMIENTO:
                verifier.toggle(protocol)
            elif key == ord("w") and protocol is Protocol.SOLDADURA:
                verifier.toggle(protocol)
    finally:
        if capture is not None:
            capture.release()
        cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
