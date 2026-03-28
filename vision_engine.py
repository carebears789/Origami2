import cv2
import numpy as np
import base64
import json
import time
from io import BytesIO

# Try importing ultralytics. If not installed, use mock detection for simplicity during tests.
try:
    from ultralytics import YOLO
    HAS_YOLO = True
except ImportError:
    HAS_YOLO = False
    print("WARNING: ultralytics YOLO not installed. VisionEngine will run in mock mode.")

class VisionEngine:
    def __init__(self, model_path="yolov11n.pt"):
        # The prompt specifies YOLOv11 or YOLO26
        # Let's initialize a mock model if actual YOLO isn't available
        self.mock_mode = not HAS_YOLO
        if not self.mock_mode:
            try:
                self.model = YOLO(model_path)
            except Exception as e:
                print(f"Failed to load YOLO model: {e}. Falling back to mock mode.")
                self.mock_mode = True

        # Track last frame time to process roughly 10fps
        self.last_frame_time = 0
        self.FRAME_DELAY = 1.0 / 10.0  # 10 fps

    def decode_image(self, base64_image: str):
        if base64_image.startswith("data:image"):
            base64_image = base64_image.split(",")[1]

        img_data = base64.b64decode(base64_image)
        np_arr = np.frombuffer(img_data, np.uint8)
        img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        return img

    def process_frame(self, base64_image: str):
        current_time = time.time()

        # Rate limit to ~10fps
        if current_time - self.last_frame_time < self.FRAME_DELAY:
            # Too fast, skip frame
            return None

        self.last_frame_time = current_time

        try:
            img = self.decode_image(base64_image)
        except Exception as e:
            print(f"Error decoding image: {e}")
            return {"corners": [], "creases": []}

        if self.mock_mode:
            return self.mock_detection()
        else:
            return self.real_detection(img)

    def real_detection(self, img):
        # Run YOLO inference
        # Assume custom trained model outputting keypoints or bounding boxes for corners
        results = self.model(img)

        detected_corners = []
        detected_creases = []

        # Process results
        for r in results:
            boxes = r.boxes
            for box in boxes:
                # Class 0 might be corner, class 1 might be valley crease, class 2 mountain crease
                cls = int(box.cls[0])
                conf = float(box.conf[0])
                # xyxyn gives normalized coordinates
                x1, y1, x2, y2 = box.xyxyn[0].tolist()
                center_x = (x1 + x2) / 2
                center_y = (y1 + y2) / 2

                if cls == 0:
                    detected_corners.append({
                        "id": f"corner_{len(detected_corners)}", # We don't know the exact ID without tracking
                        "x": center_x,
                        "y": center_y,
                        "confidence": conf
                    })
                elif cls in [1, 2]:
                    # simplistic crease representation
                    detected_creases.append({
                        "id": f"crease_{len(detected_creases)}",
                        "type": "valley" if cls == 1 else "mountain",
                        "start": {"x": x1, "y": y1},
                        "end": {"x": x2, "y": y2},
                        "confidence": conf
                    })

        return {
            "corners": detected_corners,
            "creases": detected_creases
        }

    def mock_detection(self):
        # Return mock coordinates for testing the logic
        # For step 1, ideal top_left is 0.5, 0.0
        # Let's say user is slightly off
        return {
            "corners": [
                {"id": "top_left", "x": 0.45, "y": 0.05, "confidence": 0.9},
                {"id": "top_right", "x": 1.0, "y": 0.5, "confidence": 0.95},
                {"id": "bottom_right", "x": 0.5, "y": 1.0, "confidence": 0.88},
                {"id": "bottom_left", "x": 0.0, "y": 0.5, "confidence": 0.92}
            ],
            "creases": [
                {"id": "center_diagonal", "type": "valley", "start": {"x": 0.0, "y": 0.5}, "end": {"x": 1.0, "y": 0.5}, "confidence": 0.85}
            ]
        }
