# 🚗 License Plate Detection System

A modern, real-time license plate detection system with an attractive web interface built using Flask, YOLO, and EasyOCR.

## ✨ Features

- **Real-time Detection**: Live camera feed with instant license plate recognition
- **Modern UI**: Beautiful, responsive interface with smooth animations
- **Detection History**: Track all detected plates with timestamps
- **Statistics Dashboard**: View total detections, average confidence, and session time
- **High Accuracy**: Powered by YOLO and EasyOCR for reliable results

## 🎨 Screenshots

The interface includes:
- Live video feed with overlay detections
- Current detections panel with confidence scores
- Detection history with timestamps
- Real-time statistics dashboard
- Start/Stop controls with status indicators

## 🚀 Installation

### Prerequisites

- Python 3.8 or higher
- Webcam/Camera
- YOLO model file (`yolov10x.pt`)

### Setup Steps

1. **Clone or download the project**

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Download YOLO model**
   - Place `yolov10x.pt` in the project root directory
   - Or the model will be downloaded automatically on first run

4. **Run the application**
```bash
python app.py
```

5. **Open your browser**
   - Navigate to `http://localhost:5000`
   - Click "Start Detection" to begin

## 📁 Project Structure

```
license-plate-detection/
│
├── app.py                 # Flask backend with API endpoints
├── license_plate.py       # Original standalone detection script
├── requirements.txt       # Python dependencies
├── README.md             # This file
│
├── templates/
│   └── index.html        # Main HTML template
│
└── static/
    ├── style.css         # Styling and animations
    └── script.js         # Frontend logic and API calls
```

## 🎯 How to Use

1. **Start Detection**: Click the "Start Detection" button to activate the camera
2. **View Results**: See detected license plates in real-time with confidence scores
3. **Check History**: Review all detected plates in the history panel
4. **Monitor Stats**: Track total detections, average confidence, and session time
5. **Stop Detection**: Click "Stop Detection" when finished

## 🔧 API Endpoints

- `GET /` - Main web interface
- `GET /video_feed` - Live video stream
- `GET /api/plates` - Get current and historical detections
- `GET /api/start` - Start camera detection
- `GET /api/stop` - Stop camera detection

## 🎨 Features Breakdown

### Frontend
- Responsive design that works on desktop and mobile
- Real-time updates every 500ms
- Smooth animations and transitions
- Color-coded confidence levels (High/Medium/Low)
- Session timer
- Toast notifications

### Backend
- Flask web server with threading support
- YOLO object detection
- EasyOCR text recognition
- Frame processing optimization (OCR every 10 frames)
- Duplicate detection prevention
- History management (last 50 detections)

## 🛠️ Customization

### Adjust Detection Sensitivity
In `app.py`, modify the confidence threshold:
```python
if conf > 0.3 and len(text) >= 4:  # Change 0.3 to your preferred value
```

### Change OCR Frequency
Modify frame processing interval:
```python
if frame_count % 10 == 0:  # Change 10 to process more/less frequently
```

### Update Polling Rate
In `static/script.js`, adjust update interval:
```javascript
updateInterval = setInterval(updateDetections, 500);  // Change 500ms
```

## 📝 Notes

- The system processes OCR every 10 frames for optimal performance
- Duplicate detections within 5 seconds are filtered out
- History is limited to the last 50 detections
- Camera resolution is set to 640x480 for better performance

## 🐛 Troubleshooting

**Camera not working?**
- Check if your camera is connected and not in use by another application
- Try changing the camera index in `app.py`: `cv2.VideoCapture(0)` to `cv2.VideoCapture(1)`

**Low detection accuracy?**
- Ensure good lighting conditions
- Position the camera to clearly see license plates
- Adjust the confidence threshold in the code

**Slow performance?**
- Reduce video resolution
- Increase OCR frame interval
- Disable GPU if causing issues: `reader = easyocr.Reader(['en'], gpu=False)`

## 📄 License

This project is open source and available for educational purposes.

## 🤝 Contributing

Feel free to fork, modify, and submit pull requests!

---

Made with ❤️ using Flask, YOLO, and EasyOCR
