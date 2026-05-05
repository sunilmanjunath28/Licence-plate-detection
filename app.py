from flask import Flask, render_template, Response, jsonify
import cv2
import easyocr
import numpy as np
from datetime import datetime
import threading
import time
import re

app = Flask(__name__)

# Initialize OCR reader with better settings
print("Initializing EasyOCR reader...")
reader = easyocr.Reader(['en'], gpu=False)
print("EasyOCR reader initialized successfully!")

# Global variables
camera = None
latest_plates = []
detection_history = []
is_camera_active = False
lock = threading.Lock()

def get_camera():
    global camera
    if camera is None or not camera.isOpened():
        camera = cv2.VideoCapture(0)
        # Set camera properties for better quality
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        camera.set(cv2.CAP_PROP_AUTOFOCUS, 1)
    return camera

def preprocess_for_ocr(image):
    """Advanced preprocessing for better OCR accuracy"""
    # Convert to grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # Increase contrast using CLAHE (Contrast Limited Adaptive Histogram Equalization)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    
    # Apply bilateral filter to reduce noise while keeping edges sharp
    denoised = cv2.bilateralFilter(enhanced, 11, 17, 17)
    
    # Sharpen the image
    kernel_sharpen = np.array([[-1,-1,-1],
                               [-1, 9,-1],
                               [-1,-1,-1]])
    sharpened = cv2.filter2D(denoised, -1, kernel_sharpen)
    
    # Apply adaptive thresholding
    thresh = cv2.adaptiveThreshold(
        sharpened, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
        cv2.THRESH_BINARY, 11, 2
    )
    
    # Morphological operations to clean up
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    morph = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
    
    # Also try inverted version
    inverted = cv2.bitwise_not(morph)
    
    # Try Otsu's thresholding
    _, otsu = cv2.threshold(sharpened, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    return [enhanced, sharpened, thresh, morph, inverted, otsu]

def is_valid_plate_format(text):
    """Validate if text matches common license plate patterns"""
    # Remove spaces and special characters
    clean_text = re.sub(r'[^A-Z0-9]', '', text.upper())
    
    # Must be between 4-10 characters
    if len(clean_text) < 4 or len(clean_text) > 10:
        return False
    
    # Must contain at least one letter and one number
    has_letter = bool(re.search(r'[A-Z]', clean_text))
    has_number = bool(re.search(r'[0-9]', clean_text))
    
    return has_letter and has_number

def clean_plate_text(text):
    """Clean and format detected text"""
    # Remove special characters but keep spaces temporarily
    text = re.sub(r'[^A-Z0-9\s]', '', text.upper())
    
    # Common OCR mistakes - be more conservative
    # Only apply if the character appears in a context that suggests it's wrong
    parts = text.split()
    cleaned_parts = []
    
    for part in parts:
        # If part is mostly numbers, convert ambiguous letters to numbers
        if sum(c.isdigit() for c in part) > len(part) / 2:
            part = part.replace('O', '0').replace('I', '1').replace('S', '5')
        # If part is mostly letters, keep letters
        elif sum(c.isalpha() for c in part) > len(part) / 2:
            part = part.replace('0', 'O').replace('1', 'I')
        
        cleaned_parts.append(part)
    
    return ' '.join(cleaned_parts).strip()

def extract_plate_text(image):
    """Extract license plate text with improved accuracy"""
    try:
        all_detections = []
        
        # Try multiple preprocessing methods
        processed_images = preprocess_for_ocr(image)
        
        for idx, processed in enumerate(processed_images):
            # Run OCR with optimized settings for license plates
            results = reader.readtext(
                processed,
                detail=1,
                paragraph=False,
                min_size=20,  # Increased minimum size
                text_threshold=0.6,  # Slightly lower for better recall
                low_text=0.3,
                link_threshold=0.3,
                canvas_size=2560,
                mag_ratio=2.0,  # Increased magnification
                slope_ths=0.3,  # Allow slight rotation
                ycenter_ths=0.5,
                height_ths=0.7,
                width_ths=0.9,
                add_margin=0.15  # Add margin around detected text
            )
            
            for (bbox, text, conf) in results:
                cleaned_text = clean_plate_text(text)
                
                # More lenient validation but still filter garbage
                if conf > 0.4 and len(cleaned_text) >= 4 and is_valid_plate_format(cleaned_text):
                    all_detections.append({
                        'text': cleaned_text,
                        'confidence': conf,
                        'method': idx
                    })
        
        # Remove duplicates and keep highest confidence
        unique_plates = {}
        for detection in all_detections:
            text = detection['text']
            # Also check for very similar texts (edit distance)
            found_similar = False
            for existing_text in list(unique_plates.keys()):
                # Simple similarity check
                if abs(len(text) - len(existing_text)) <= 1:
                    similarity = sum(a == b for a, b in zip(text, existing_text)) / max(len(text), len(existing_text))
                    if similarity > 0.8:
                        found_similar = True
                        if detection['confidence'] > unique_plates[existing_text]['confidence']:
                            del unique_plates[existing_text]
                            unique_plates[text] = detection
                        break
            
            if not found_similar:
                if text not in unique_plates or detection['confidence'] > unique_plates[text]['confidence']:
                    unique_plates[text] = detection
        
        # Format results
        plates = []
        for text, detection in unique_plates.items():
            plates.append({
                'text': text,
                'confidence': round(detection['confidence'] * 100, 2),
                'timestamp': datetime.now().strftime('%H:%M:%S')
            })
        
        # Sort by confidence
        plates.sort(key=lambda x: x['confidence'], reverse=True)
        
        return plates[:5]  # Return top 5 detections
        
    except Exception as e:
        print(f"OCR Error: {e}")
        return []

def generate_frames():
    global latest_plates, detection_history, is_camera_active
    
    cap = get_camera()
    frame_count = 0
    
    while is_camera_active:
        ret, frame = cap.read()
        if not ret:
            break
        
        frame_count += 1
        
        # Use higher resolution for better OCR
        display_frame = cv2.resize(frame, (1280, 720))
        
        # Run OCR every 15 frames (balance between speed and accuracy)
        if frame_count % 15 == 0:
            plates = extract_plate_text(frame)
            
            with lock:
                latest_plates = plates
                
                # Add to history (avoid duplicates within 3 seconds)
                for plate in plates:
                    # Check for similar plates in recent history
                    is_duplicate = False
                    for h in detection_history[-10:]:
                        if h['text'] == plate['text']:
                            try:
                                time_diff = abs((datetime.now() - datetime.strptime(h['timestamp'], '%H:%M:%S')).seconds)
                                if time_diff < 3:
                                    is_duplicate = True
                                    break
                            except:
                                pass
                    
                    if not is_duplicate:
                        detection_history.append(plate)
                        print(f"✓ Detected: {plate['text']} | Confidence: {plate['confidence']}%")
                        if len(detection_history) > 100:
                            detection_history.pop(0)
        
        # Draw detection boxes and text
        y_pos = 50
        for i, plate in enumerate(latest_plates):
            # Color based on confidence
            if plate['confidence'] >= 70:
                color = (0, 255, 0)  # Green
            elif plate['confidence'] >= 50:
                color = (0, 255, 255)  # Yellow
            else:
                color = (0, 165, 255)  # Orange
            
            text = f"#{i+1}: {plate['text']} ({plate['confidence']:.1f}%)"
            
            # Draw background rectangle for better visibility
            (text_width, text_height), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)
            cv2.rectangle(display_frame, (15, y_pos - 30), (25 + text_width, y_pos + 5), (0, 0, 0), -1)
            
            cv2.putText(display_frame, text, (20, y_pos),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
            y_pos += 45
        
        # Draw status bar
        status_text = f"Detections: {len(latest_plates)} | Frame: {frame_count} | Active"
        cv2.rectangle(display_frame, (0, display_frame.shape[0]-40), 
                     (display_frame.shape[1], display_frame.shape[0]), (0, 0, 0), -1)
        cv2.putText(display_frame, status_text, (20, display_frame.shape[0]-15),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        
        # Encode frame with better quality
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 90]
        ret, buffer = cv2.imencode('.jpg', display_frame, encode_param)
        frame = buffer.tobytes()
        
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
        
        time.sleep(0.025)  # ~40 FPS

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/video_feed')
def video_feed():
    global is_camera_active
    is_camera_active = True
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/plates')
def get_plates():
    with lock:
        return jsonify({
            'current': latest_plates,
            'history': detection_history[-20:]
        })

@app.route('/api/start')
def start_camera():
    global is_camera_active
    is_camera_active = True
    return jsonify({'status': 'started'})

@app.route('/api/stop')
def stop_camera():
    global is_camera_active, camera
    is_camera_active = False
    if camera is not None:
        camera.release()
        camera = None
    return jsonify({'status': 'stopped'})

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🚗 License Plate Detection System")
    print("="*60)
    print("Server starting...")
    print("Open your browser and navigate to: http://localhost:5000")
    print("="*60 + "\n")
    app.run(debug=True, threaded=True, host='0.0.0.0', port=5000)
