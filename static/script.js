// DOM Elements
const videoFeed = document.getElementById('videoFeed');
const videoOverlay = document.getElementById('videoOverlay');
const startBtn = document.getElementById('startBtn');
const stopBtn = document.getElementById('stopBtn');
const statusBadge = document.getElementById('statusBadge');
const currentDetections = document.getElementById('currentDetections');
const detectionHistory = document.getElementById('detectionHistory');
const currentCount = document.getElementById('currentCount');
const historyCount = document.getElementById('historyCount');
const totalDetections = document.getElementById('totalDetections');
const avgConfidence = document.getElementById('avgConfidence');
const sessionTime = document.getElementById('sessionTime');

// State
let isActive = false;
let updateInterval = null;
let sessionStartTime = null;
let timerInterval = null;
let allDetections = [];

// Start Detection
startBtn.addEventListener('click', async () => {
    try {
        const response = await fetch('/api/start');
        const data = await response.json();
        
        if (data.status === 'started') {
            isActive = true;
            videoFeed.src = '/video_feed?' + new Date().getTime();
            videoOverlay.classList.add('hidden');
            
            startBtn.disabled = true;
            stopBtn.disabled = false;
            
            statusBadge.classList.add('active');
            statusBadge.querySelector('span').textContent = 'Active';
            
            // Start session timer
            sessionStartTime = Date.now();
            startTimer();
            
            // Start polling for detections
            updateInterval = setInterval(updateDetections, 500);
            
            showNotification('Detection started', 'success');
        }
    } catch (error) {
        console.error('Error starting detection:', error);
        showNotification('Failed to start detection', 'error');
    }
});

// Stop Detection
stopBtn.addEventListener('click', async () => {
    try {
        const response = await fetch('/api/stop');
        const data = await response.json();
        
        if (data.status === 'stopped') {
            isActive = false;
            videoFeed.src = '';
            videoOverlay.classList.remove('hidden');
            
            startBtn.disabled = false;
            stopBtn.disabled = true;
            
            statusBadge.classList.remove('active');
            statusBadge.querySelector('span').textContent = 'Offline';
            
            // Stop updates
            clearInterval(updateInterval);
            clearInterval(timerInterval);
            
            showNotification('Detection stopped', 'info');
        }
    } catch (error) {
        console.error('Error stopping detection:', error);
        showNotification('Failed to stop detection', 'error');
    }
});

// Update Detections
async function updateDetections() {
    try {
        const response = await fetch('/api/plates');
        const data = await response.json();
        
        // Update current detections
        updateCurrentDetections(data.current);
        
        // Update history
        updateHistory(data.history);
        
        // Update statistics
        updateStatistics(data.history);
        
    } catch (error) {
        console.error('Error fetching detections:', error);
    }
}

// Update Current Detections Display
function updateCurrentDetections(plates) {
    currentCount.textContent = plates.length;
    
    if (plates.length === 0) {
        currentDetections.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-search"></i>
                <p>No plates detected yet</p>
            </div>
        `;
        return;
    }
    
    currentDetections.innerHTML = plates.map(plate => `
        <div class="detection-item">
            <div class="plate-text">${plate.text}</div>
            <div class="detection-meta">
                <span class="confidence ${getConfidenceClass(plate.confidence)}">
                    <i class="fas fa-check"></i>
                    ${plate.confidence}%
                </span>
                <span class="timestamp">
                    <i class="fas fa-clock"></i>
                    ${plate.timestamp}
                </span>
            </div>
        </div>
    `).join('');
}

// Update History Display
function updateHistory(history) {
    historyCount.textContent = history.length;
    
    if (history.length === 0) {
        detectionHistory.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-clock"></i>
                <p>No history available</p>
            </div>
        `;
        return;
    }
    
    // Show most recent first
    const recentHistory = [...history].reverse();
    
    detectionHistory.innerHTML = recentHistory.map(plate => `
        <div class="detection-item">
            <div class="plate-text">${plate.text}</div>
            <div class="detection-meta">
                <span class="confidence ${getConfidenceClass(plate.confidence)}">
                    <i class="fas fa-check"></i>
                    ${plate.confidence}%
                </span>
                <span class="timestamp">
                    <i class="fas fa-clock"></i>
                    ${plate.timestamp}
                </span>
            </div>
        </div>
    `).join('');
}

// Update Statistics
function updateStatistics(history) {
    totalDetections.textContent = history.length;
    
    if (history.length > 0) {
        const avgConf = history.reduce((sum, p) => sum + p.confidence, 0) / history.length;
        avgConfidence.textContent = Math.round(avgConf) + '%';
    } else {
        avgConfidence.textContent = '0%';
    }
}

// Get Confidence Class
function getConfidenceClass(confidence) {
    if (confidence >= 70) return 'high';
    if (confidence >= 50) return 'medium';
    return 'low';
}

// Session Timer
function startTimer() {
    timerInterval = setInterval(() => {
        const elapsed = Math.floor((Date.now() - sessionStartTime) / 1000);
        const minutes = Math.floor(elapsed / 60);
        const seconds = elapsed % 60;
        sessionTime.textContent = `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;
    }, 1000);
}

// Notification System
function showNotification(message, type) {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
        <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-circle' : 'info-circle'}"></i>
        <span>${message}</span>
    `;
    
    // Add styles
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: ${type === 'success' ? '#10b981' : type === 'error' ? '#ef4444' : '#3b82f6'};
        color: white;
        padding: 15px 20px;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        display: flex;
        align-items: center;
        gap: 10px;
        z-index: 1000;
        animation: slideIn 0.3s ease;
    `;
    
    document.body.appendChild(notification);
    
    // Remove after 3 seconds
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// Add notification animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from {
            transform: translateX(400px);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    @keyframes slideOut {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(400px);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);

// Initialize
console.log('License Plate Detection System Ready');
