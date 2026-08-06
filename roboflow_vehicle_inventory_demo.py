# author: codex | 2026-08-05
"""Detect and annotate vehicle inventory with Roboflow Supervision."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
import supervision as sv
from ultralytics import YOLO


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "assets" / "luxury-dealership-source.jpg"
OUTPUT = ROOT / "assets" / "luxury-dealership-detected.jpg"
SUMMARY = ROOT / "assets" / "luxury-dealership-detection-summary.json"
MODEL = "yolo11s.pt"
VEHICLE_CLASS_IDS = {2, 3, 5, 7}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    model = YOLO(MODEL)
    result = model.predict(str(SOURCE), conf=0.25, iou=0.45, verbose=False)[0]
    detections = sv.Detections.from_ultralytics(result)
    mask = np.isin(detections.class_id, list(VEHICLE_CLASS_IDS))
    vehicles = detections[mask]

    labels = [
        f"{result.names[int(class_id)]} {confidence:.0%}"
        for class_id, confidence in zip(vehicles.class_id, vehicles.confidence, strict=True)
    ]
    image = cv2.imread(str(SOURCE))
    annotated = sv.BoxAnnotator(thickness=3).annotate(scene=image.copy(), detections=vehicles)
    annotated = sv.LabelAnnotator(text_scale=0.7, text_thickness=2).annotate(
        scene=annotated,
        detections=vehicles,
        labels=labels,
    )
    cv2.imwrite(str(OUTPUT), annotated)

    classes: dict[str, int] = {}
    for class_id in vehicles.class_id:
        label = result.names[int(class_id)]
        classes[label] = classes.get(label, 0) + 1
    receipt = {
        "_author": "codex",
        "_created": "2026-08-05",
        "checked_et": datetime.now().astimezone().isoformat(timespec="seconds"),
        "model": MODEL,
        "annotation_layer": f"supervision {sv.__version__}",
        "source_credit": "Omar Ramadan / Pexels photo 25857424",
        "source_license_url": "https://www.pexels.com/license/",
        "source_sha256": sha256(SOURCE),
        "output_sha256": sha256(OUTPUT),
        "vehicle_count": len(vehicles),
        "classes": classes,
        "detections": [
            {
                "class": result.names[int(class_id)],
                "confidence": round(float(confidence), 4),
                "xyxy": [round(float(value), 2) for value in xyxy],
            }
            for class_id, confidence, xyxy in zip(
                vehicles.class_id,
                vehicles.confidence,
                vehicles.xyxy,
                strict=True,
            )
        ],
    }
    SUMMARY.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))
    return 0 if len(vehicles) else 1


if __name__ == "__main__":
    raise SystemExit(main())
