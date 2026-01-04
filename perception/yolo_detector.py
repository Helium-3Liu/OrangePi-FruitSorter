# perception/yolo_detector.py
import cv2
import numpy as np
import time
from ultralytics import YOLO

class YoloDetector:
    def __init__(self, model_path="models/best.onnx"):
        print("[YOLO] Initializing YOLO detector...")
        
        # Fixed model path
        self.model_path = model_path
        self.model = None
        self.class_names = {}
        self.confidence_threshold = 0.4
        
        # Camera warm-up state
        self.camera_warmed_up = False
        self.warm_up_start_time = 0
        
        # Load model
        self._load_model()
        
        if self.model is not None:
            print(f"[YOLO] Detector ready. Classes: {len(self.class_names)}")
        else:
            print("[YOLO] ERROR: Detector initialization failed")

    def _load_model(self):
        """Load YOLO model from fixed path"""
        try:
            print(f"[YOLO] Loading model: {self.model_path}")
            self.model = YOLO(self.model_path)
            
            # Get class names
            if hasattr(self.model, 'names'):
                self.class_names = self.model.names
            else:
                # Default class names matching training order
                self.class_names = {
                    0: "apple",
                    1: "avocado",
                    2: "banana",
                    3: "lemon",
                    4: "mandarin",
                    5: "mango",
                    6: "pear",
                    7: "persimmon",
                    8: "pomegranate",
                    9: "strawberry"
                }
            
            print(f"[YOLO] Model loaded. Classes: {self.class_names}")
            
        except Exception as e:
            print(f"[YOLO] ERROR: Model load failed: {e}")

    def set_confidence_threshold(self, threshold):
        """Set confidence threshold"""
        self.confidence_threshold = max(0.1, min(0.99, threshold))
        print(f"[YOLO] Confidence: {self.confidence_threshold}")

    def _ensure_camera_warm_up(self, camera):
        """Ensure camera is warmed up before detection"""
        if self.camera_warmed_up:
            return True
            
        print("[YOLO] Camera warm-up...")
        warm_up_frames = 0
        start_time = time.time()
        
        while time.time() - start_time < 2.0:  # Warm up for 2 seconds
            frame = camera.get_frame()
            if frame is not None:
                warm_up_frames += 1
            time.sleep(0.05)  # 20 FPS during warm-up
        
        self.camera_warmed_up = True
        print(f"[YOLO] Warm-up complete: {warm_up_frames} frames")
        return True

    def _detect_single_frame(self, camera, target_fruit):
        """Detect target fruit in a single frame"""
        frame = camera.get_frame()
        if frame is None:
            print("[YOLO] ERROR: No frame from camera")
            return None
        
        try:
            # Ensure correct image format
            if len(frame.shape) == 2:
                frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
            
            # Run detection
            results = self.model(frame, conf=self.confidence_threshold, 
                               verbose=False, max_det=10)
            
            if results and len(results) > 0:
                boxes = results[0].boxes
                
                if boxes is not None and len(boxes) > 0:
                    target_detections = []
                    
                    for box in boxes:
                        try:
                            # Get bounding box in xywh format (center coordinates)
                            x, y, w, h = box.xywh[0].cpu().numpy()
                            conf = float(box.conf[0].cpu().numpy())
                            cls_id = int(box.cls[0].cpu().numpy())
                            y = y
                            
                            # Get class name
                            class_name = self.class_names.get(cls_id, f"class_{cls_id}")
                            
                            # Only keep target fruit
                            if class_name.lower() == target_fruit.lower():
                                # Camera coordinates: 
                                # x: 0 to 640 (0 = left, 640 = right)
                                # y: 0 to 480 (0 = top, 480 = bottom)
                                target_detections.append({
                                    "class": class_name,
                                    "bbox": [float(x), float(y)],  # Center point (x, y)
                                    "conf": conf,
                                    "width": float(w),
                                    "height": float(h),
                                    "class_id": cls_id
                                })
                                
                        except Exception as e:
                            print(f"[YOLO] WARNING: Box processing error: {e}")
                            continue
                    
                    # Return the detection with highest confidence
                    if target_detections:
                        best_det = max(target_detections, key=lambda d: d["conf"])
                        print(f"[YOLO] Found {target_fruit} at ({best_det['bbox'][0]:.1f}, {best_det['bbox'][1]:.1f}), conf={best_det['conf']:.3f}")
                        return best_det
            
            print(f"[YOLO] No {target_fruit} detected in this frame")
            return None
            
        except Exception as e:
            print(f"[YOLO] ERROR: Detection failed: {e}")
            return None

    def detect(self, frame):
        """Legacy single frame detection (for backward compatibility)"""
        if self.model is None or frame is None:
            return []
        
        try:
            # Ensure correct image format
            if len(frame.shape) == 2:
                frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
            
            # Run detection
            results = self.model(frame, conf=self.confidence_threshold, 
                               verbose=False, max_det=10)
            
            detections = []
            
            if results and len(results) > 0:
                boxes = results[0].boxes
                
                if boxes is not None and len(boxes) > 0:
                    for box in boxes:
                        try:
                            x, y, w, h = box.xywh[0].cpu().numpy()
                            conf = float(box.conf[0].cpu().numpy())
                            cls_id = int(box.cls[0].cpu().numpy())
                            class_name = self.class_names.get(cls_id, f"class_{cls_id}")
                            
                            detections.append({
                                "class": class_name,
                                "bbox": [float(x), float(y)],
                                "conf": conf,
                                "width": float(w),
                                "height": float(h),
                                "class_id": cls_id
                            })
                            
                        except Exception as e:
                            print(f"[YOLO] WARNING: Box error: {e}")
                            continue
            
            return detections
            
        except Exception as e:
            print(f"[YOLO] ERROR: Detection failed: {e}")
            return []

    def detect_robust(self, camera, target_fruit, max_retries=3):
        """
        Robust detection with retry logic
        Args:
            camera: Camera object
            target_fruit: Fruit name to detect
            max_retries: Maximum retry attempts
        Returns:
            detection dict or None if not found
        """
        print(f"[YOLO] Robust detection for: {target_fruit}, max retries: {max_retries}")
        
        # Ensure camera is warmed up
        self._ensure_camera_warm_up(camera)
        
        # Try detection with retries
        for attempt in range(max_retries):
            print(f"[YOLO] Attempt {attempt+1}/{max_retries}")
            
            # Single frame detection
            detection = self._detect_single_frame(camera, target_fruit)
            
            if detection is not None:
                # Verify detection quality
                if detection["conf"] >= self.confidence_threshold:
                    print(f"[YOLO] Successful detection on attempt {attempt+1}")
                    print(f"[YOLO] Position: ({detection['bbox'][0]:.1f}, {detection['bbox'][1]:.1f})")
                    return detection
                else:
                    print(f"[YOLO] Low confidence: {detection['conf']:.3f} < {self.confidence_threshold}")
            
            # Wait before retry
            if attempt < max_retries - 1:
                print("[YOLO] Waiting 0.5s before retry...")
                time.sleep(0.5)
        
        print(f"[YOLO] Failed to detect {target_fruit} after {max_retries} attempts")
        return None

    def is_ready(self):
        """Check if detector is ready"""
        return self.model is not None
    
    def get_class_names(self):
        """Get class names"""
        return self.class_names