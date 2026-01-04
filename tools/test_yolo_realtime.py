#!/usr/bin/env python3
"""
实时测试YOLO模型识别准确率
按Q退出
"""
import cv2
import numpy as np
import os
import sys
import time

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Try to use Ultralytics YOLO for better visualization
try:
    from ultralytics import YOLO
    USE_ULTRALYTICS = True
    print("Using Ultralytics YOLO for better visualization")
except ImportError:
    USE_ULTRALYTICS = False
    print("Ultralytics not available, using custom detector")
    from perception.yolo_detector import YoloDetector

def test_with_ultralytics():
    """使用Ultralytics YOLO进行测试"""
    print("\n" + "="*60)
    print("YOLO Model Accuracy Test")
    print("="*60)
    
    # 检查模型文件
    model_files = [
        "models/best.pt",
        "models/best.onnx",
        "best.pt",
        "best.onnx",
        "runs/detect/train/weights/best.pt"
    ]
    
    model_path = None
    for file in model_files:
        if os.path.exists(file):
            model_path = file
            print(f"Found model: {file}")
            break
    
    if not model_path:
        print("No model file found!")
        return
    
    # 加载模型
    print(f"Loading model: {model_path}")
    try:
        model = YOLO(model_path)
        print(f"Model loaded successfully")
        print(f"Model classes: {model.names}")
    except Exception as e:
        print(f"Failed to load model: {e}")
        return
    
    # 打开摄像头
    print("\nOpening camera...")
    cap = cv2.VideoCapture('/dev/video0', cv2.CAP_V4L2)
    if not cap.isOpened():
        print("Failed to open camera")
        return
    
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    print("\nPress 'Q' to quit")
    print("Press 'S' to save current frame")
    print("="*60)
    
    frame_count = 0
    detection_count = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            print("Failed to read frame")
            break
        
        frame_count += 1
        
        # 运行检测
        start_time = time.time()
        results = model(frame, conf=0.5, verbose=False)
        inference_time = (time.time() - start_time) * 1000
        
        # 获取检测结果
        annotated_frame = results[0].plot()
        
        # 显示信息
        fps_text = f"FPS: {1000/inference_time:.1f}" if inference_time > 0 else "FPS: --"
        cv2.putText(annotated_frame, fps_text, (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # 显示检测到的物体
        boxes = results[0].boxes
        if boxes is not None:
            detections = len(boxes)
            detection_count += detections
            
            # 显示检测数量
            cv2.putText(annotated_frame, f"Detections: {detections}", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # 显示每个检测的类别和置信度
            y_offset = 90
            fruit_counts = {}
            
            for box in boxes:
                cls = int(box.cls[0].cpu().numpy())
                conf = box.conf[0].cpu().numpy()
                class_name = model.names[cls]
                
                # 统计
                fruit_counts[class_name] = fruit_counts.get(class_name, 0) + 1
                
                # 在图像上显示
                text = f"{class_name}: {conf:.2f}"
                cv2.putText(annotated_frame, text, (10, y_offset),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 255), 2)
                y_offset += 25
            
            # 显示统计信息
            stats_y = 300
            cv2.putText(annotated_frame, "Statistics:", (10, stats_y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
            stats_y += 25
            
            for fruit, count in fruit_counts.items():
                text = f"{fruit}: {count}"
                cv2.putText(annotated_frame, text, (10, stats_y),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
                stats_y += 25
        
        # 显示帧编号
        cv2.putText(annotated_frame, f"Frame: {frame_count}", (10, annotated_frame.shape[0] - 20),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # 显示
        cv2.imshow("YOLO Real-time Detection", annotated_frame)
        
        # 按键处理
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            # 保存当前帧
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"detection_test_{timestamp}.jpg"
            cv2.imwrite(filename, annotated_frame)
            print(f"Frame saved as {filename}")
    
    # 统计信息
    print("\n" + "="*60)
    print("Test Statistics:")
    print(f"Total frames processed: {frame_count}")
    print(f"Total detections: {detection_count}")
    if frame_count > 0:
        print(f"Average detections per frame: {detection_count/frame_count:.2f}")
    print("="*60)
    
    cap.release()
    cv2.destroyAllWindows()

def test_with_custom_detector():
    """使用自定义检测器测试"""
    print("\nUsing custom YOLO detector")
    
    from perception.yolo_detector import YoloDetector
    
    # 初始化检测器
    detector = YoloDetector("models/best.onnx")
    if not detector.is_ready():
        print("Detector failed to initialize")
        return
    
    # 打开摄像头
    cap = cv2.VideoCapture('/dev/video0', cv2.CAP_V4L2)
    if not cap.isOpened():
        print("Failed to open camera")
        return
    
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    print("\nPress 'Q' to quit")
    print("Press 'S' to save current frame")
    
    frame_count = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        frame_count += 1
        
        # 运行检测
        start_time = time.time()
        detections = detector.detect(frame)
        inference_time = (time.time() - start_time) * 1000
        
        # 创建显示图像
        display = frame.copy()
        
        # 绘制检测结果
        for det in detections:
            cx, cy = det['bbox'][:2]
            conf = det['conf']
            class_name = det['class']
            
            # 绘制中心点
            cv2.circle(display, (int(cx), int(cy)), 10, (0, 255, 0), -1)
            
            # 绘制文本
            text = f"{class_name}: {conf:.2f}"
            cv2.putText(display, text, (int(cx) - 30, int(cy) - 20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        # 显示信息
        fps_text = f"FPS: {1000/inference_time:.1f}" if inference_time > 0 else "FPS: --"
        cv2.putText(display, fps_text, (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(display, f"Detections: {len(detections)}", (10, 60),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # 显示
        cv2.imshow("Custom YOLO Detection", display)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"custom_detection_{timestamp}.jpg"
            cv2.imwrite(filename, display)
            print(f"Frame saved as {filename}")
    
    cap.release()
    cv2.destroyAllWindows()

def main():
    print("YOLO Model Accuracy Test")
    print("="*60)
    
    # 选择测试方法
    if USE_ULTRALYTICS:
        print("1. Using Ultralytics YOLO (recommended)")
        print("2. Using custom YOLO detector")
        
        choice = input("\nSelect method (1 or 2): ").strip()
        
        if choice == "1":
            test_with_ultralytics()
        elif choice == "2":
            test_with_custom_detector()
        else:
            print("Invalid choice, using Ultralytics")
            test_with_ultralytics()
    else:
        print("Ultralytics not available, using custom detector")
        test_with_custom_detector()

if __name__ == "__main__":
    main()