from pathlib import Path
import numpy as np
from ultralytics import YOLO

from Buffers.buffer import Buffer

PARENT_DIR = Path(__file__).resolve().parent.parent


def process_producer(buffer: Buffer):
    print(f"[Productor] Proceso iniciado.")

    try:
        img_dir = PARENT_DIR / "Modelo" / "UC3M-LP" / "images" / "val"

        model = YOLO(str(PARENT_DIR / "Modelo" / "weights" / "best.pt"))
        print(
            f"[Productor] Modelo cargado desde: {PARENT_DIR / "Modelo" / "weights" / "best.pt"}"
        )

        # 1) Selección de imágenes de entrada
        img_format = {".jpg", ".jpeg", ".png"}
        img = sorted(
            [img for img in img_dir.iterdir() if img.suffix.lower() in img_format]
        )

        if not img:
            print(
                f"[Productor] No se encontraron imágenes con formatos válidos en {img_dir}"
            )
            return

        # 2) Preprocesamiento de la imagen limitando los tamaños a 640 x 640 (letterbox y normalización a [0, 1])
        # 3) Extracción de características multiescala mediante el backbone CNN (bloques C3k2 y SPPF)
        # 4) Fusión multiescala semántica y espacial mediante el neck FPN-PAN
        # 5) Predicción de cajas delimitadoras, confianza y máscaras.
        # 6) Postprocesamiento, descarte de predicciones con confianza menor a 0.25 y de cajas con IoU mayor a 0.7
        results = model.predict(
            source=str(img_dir),
            imgsz=640,
            batch=8,
            conf=0.25,
            iou=0.7,
            stream=True,
            verbose=False,
            retina_masks=True,
        )

        detections_total = 0
        for result in results:
            detections = []
            if result.masks is not None:
                masks = result.masks.data.cpu().numpy()
                confs = result.boxes.conf.cpu().numpy()

                for mask, conf in zip(masks, confs):
                    binary_mask = (mask > 0.5).astype(np.uint8)
                    detections.append(
                        {
                            "conf": float(conf),
                            "mask": binary_mask,
                        }
                    )
                    detections_total += 1

            # Payload para el proceso consumidor
            payload = {
                "img_path": str(result.path),
                "detections": detections,
            }
            buffer.enqueue(payload)

        print(
            f"[Productor] Proceso finalizado ({len(img)} imágenes y {detections_total} placas detectadas)."
        )
    finally:
        buffer.enqueue(None)
