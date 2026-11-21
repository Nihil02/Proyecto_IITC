from pathlib import Path
import cv2
import numpy as np

from Buffers.buffer import Buffer

PARENT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PARENT_DIR / "Output"


def process_consumer(buffer: Buffer):
    print(f"[Consumidor] Proceso iniciado.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    detections_total = 0

    h, w = 96, 288
    corners_dst = np.array(
        [[0, 0], [w - 1, 0], [0, h - 1], [w - 1, h - 1]],
        dtype=np.float32,
    )

    while True:
        payload = buffer.dequeue()
        if payload is None:
            print(f"[Consumidor] Payload vacio")
            break

        detections = payload["detections"]
        if not detections:
            continue

        img_path = Path(payload["img_path"])
        img_ori = cv2.imread(str(img_path))

        for idx, det in enumerate(detections):
            # 7) Extracción de máscara binaria y esquinas
            mask = det["mask"] * 255
            outline, _ = cv2.findContours(
                mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            if not outline:
                continue

            max_outline = max(outline, key=cv2.contourArea)
            perimeter = cv2.arcLength(max_outline, True)
            approx = cv2.approxPolyDP(max_outline, 0.03 * perimeter, True)

            if len(approx) == 4:
                corners = approx
            else:
                rect = cv2.minAreaRect(max_outline)
                corners = cv2.boxPoints(rect)

            pts = corners.reshape(4, 2).astype(np.float32)
            pts_sum = pts.sum(axis=1)
            pts_diff = np.diff(pts, axis=1).ravel()

            corners_src = np.array(
                [
                    pts[np.argmin(pts_sum)],  # sup-izq
                    pts[np.argmin(pts_diff)],  # sup-der
                    pts[np.argmax(pts_diff)],  # inf-izq
                    pts[np.argmax(pts_sum)],  # inf-der
                ],
                dtype=np.float32,
            )

            # 8) Rectificación de la imagen por homografia
            H, _ = cv2.findHomography(corners_src, corners_dst)
            plate = cv2.warpPerspective(img_ori, H, (w, h))

            output = OUTPUT_DIR / f"{img_path.stem}_placa_{idx}.png"
            cv2.imwrite(str(output), plate)
            detections_total += 1

    print(
        f"[Consumidor] Finalizado ({detections_total} placas rectificadas en {OUTPUT_DIR})."
    )
