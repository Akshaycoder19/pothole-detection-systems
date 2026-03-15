# detector.py
import cv2
from ultralytics import YOLO
import os
import torch
import time
import glob
import random

class PotholeDetector:  # <-- YEH CLASS NAME IMPORTANT HAI
    def __init__(self, model_path='models/best.pt'):
        # Model load karne se pehle safe globals allow karo
        from ultralytics.nn.tasks import DetectionModel
        torch.serialization.add_safe_globals([DetectionModel])
        
        # Ab model load karo
        self.model = YOLO(model_path)
        self.conf_threshold = 0.35
        
    def detect_image(self, image_path):
        """Fast detection on image with bounding boxes"""
        img = cv2.imread(image_path)
        results = self.model(img, conf=self.conf_threshold)[0]
        
        detections = []
        for box in results.boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            conf = float(box.conf[0])
            
            detections.append({
                'bbox': [x1, y1, x2, y2],
                'confidence': conf,
                'area': (x2-x1) * (y2-y1)
            })
            
            # Draw bounding box with color based on confidence
            color = (0, 255, 0) if conf > 0.7 else (0, 255, 255) if conf > 0.5 else (0, 165, 255)
            cv2.rectangle(img, (x1, y1), (x2, y2), color, 3)
            
            # Add label
            label = f"Pothole {conf:.2f}"
            cv2.putText(img, label, (x1, y1-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        
        # Save result
        filename = os.path.basename(image_path)
        output_path = f"results/detected_{filename}"
        cv2.imwrite(output_path, img)
        
        return output_path, detections
    
    def detect_video(self, video_path):
        """Process video and add bounding boxes - with progress"""
        cap = cv2.VideoCapture(video_path)
        fps = int(cap.get(cv2.CAP_PROP_FPS))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        filename = os.path.basename(video_path)
        output_path = f"results/processed_{filename}"
        
        # Define codec and create VideoWriter
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        
        frame_count = 0
        total_potholes = 0
        
        print(f"🎥 Processing video: {filename} ({total_frames} frames)")
        
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            
            # Process every 2nd frame for speed
            if frame_count % 2 == 0:
                results = self.model(frame, conf=self.conf_threshold)[0]
                
                for box in results.boxes:
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    conf = float(box.conf[0])
                    
                    # Draw bounding box with color
                    color = (0, 255, 0) if conf > 0.7 else (0, 255, 255) if conf > 0.5 else (0, 165, 255)
                    
                    # Rectangle
                    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 3)
                    
                    # Label with confidence
                    label = f"Pothole {conf:.2f}"
                    cv2.putText(frame, label, (x1, y1-10),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                    
                    total_potholes += 1
            
            # Add frame counter and progress
            progress = (frame_count / total_frames) * 100 if total_frames > 0 else 0
            cv2.putText(frame, f"Frame: {frame_count}/{total_frames}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            out.write(frame)
            frame_count += 1
            
            # Print progress every 100 frames
            if frame_count % 100 == 0:
                print(f"   Progress: {frame_count}/{total_frames} frames ({progress:.1f}%)")
        
        cap.release()
        out.release()
        
        print(f"✅ Video processed: {total_potholes} potholes detected in {frame_count} frames")
        return output_path
    
    def process_video_stream(self, video_path):
        """
        Streamlit style video processing - realtime effect
        Returns: List of processed frame paths
        """
        cap = cv2.VideoCapture(video_path)
        fps = int(cap.get(cv2.CAP_PROP_FPS))
        
        # Create temp directory for frames
        frames_dir = f"results/frames_{int(time.time())}"
        os.makedirs(frames_dir, exist_ok=True)
        
        frame_paths = []
        frame_count = 0
        
        print(f"🎥 Processing video for streaming: {video_path} ({fps} fps)")
        
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            
            # Process every frame for smooth effect
            results = self.model(frame, conf=self.conf_threshold)[0]
            
            # Draw boxes
            for box in results.boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                conf = float(box.conf[0])
                
                color = (0, 255, 0) if conf > 0.7 else (0, 255, 255) if conf > 0.5 else (0, 165, 255)
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 3)
                
                label = f"Pothole {conf:.2f}"
                cv2.putText(frame, label, (x1, y1-10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            
            # Save frame
            frame_path = f"{frames_dir}/frame_{frame_count:06d}.jpg"
            cv2.imwrite(frame_path, frame)
            frame_paths.append(frame_path)
            
            frame_count += 1
            
            # Progress update every 30 frames
            if frame_count % 30 == 0:
                print(f"📸 Processed {frame_count} frames")
        
        cap.release()
        print(f"✅ Video streaming ready: {frame_count} frames")
        return frame_paths, frame_count, fps
    
    def detect_folder(self, folder_path):
        """Process all images in a folder"""
        results = []
        image_files = glob.glob(f"{folder_path}/*.jpg") + glob.glob(f"{folder_path}/*.png") + glob.glob(f"{folder_path}/*.jpeg")
        
        for img_path in image_files:
            output, detections = self.detect_image(img_path)
            results.append({
                'file': os.path.basename(img_path),
                'detections': len(detections),
                'output': output,
                'timestamp': time.time()
            })
        return results