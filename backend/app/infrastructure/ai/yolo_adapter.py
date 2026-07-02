"""Ultralytics YOLOv8 adapter; one instance holds one loaded model."""

from pathlib import Path

from app.domain.interfaces.ai import IAIModel, ModelDetection
from app.domain.value_objects import BoundingBox


class YOLOv8Adapter(IAIModel):
    def __init__(self, weights_path: Path) -> None:
        if not weights_path.is_file():
            raise FileNotFoundError(
                f"Trained four-class weights are missing: {weights_path}"
            )
        try:
            from ultralytics import YOLO
        except ImportError as exc:
            raise RuntimeError(
                "Install backend/requirements-ai.txt in the worker environment."
            ) from exc
        self._model = YOLO(str(weights_path))

    def detect(self, image: object) -> list[ModelDetection]:
        results = self._model.predict(source=image, verbose=False)
        detections: list[ModelDetection] = []
        for result in results:
            names = result.names
            for box in result.boxes:
                class_index = int(box.cls.item())
                x1, y1, x2, y2 = (float(value) for value in box.xyxy[0].tolist())
                detections.append(
                    ModelDetection(
                        class_code=str(names[class_index]),
                        confidence=float(box.conf.item()),
                        bounding_box=BoundingBox(x1, y1, x2 - x1, y2 - y1),
                    )
                )
        return detections
