/**
 * Vigilant — Dashboard JavaScript
 * Real-time WebSocket communication, chart updates, and UI management.
 */

// ═══════════════════════════════════════════════════
// State
// ═══════════════════════════════════════════════════

const state = {
    monitoring: false,
    socket: null,
    fatigueHistory: [],
    historyMaxLen: 60,
    startTime: null,
    durationInterval: null,
};

// ═══════════════════════════════════════════════════
// DOM Elements
// ═══════════════════════════════════════════════════

const DOM = {
    // Header
    statusDot: document.getElementById('statusDot'),
    statusText: document.getElementById('statusText'),
    btnStart: document.getElementById('btnStart'),
    btnStop: document.getElementById('btnStop'),
    btnDismiss: document.getElementById('btnDismiss'),
    fpsBadge: document.getElementById('fpsBadge'),

    // Video
    videoFeed: document.getElementById('videoFeed'),
    videoPlaceholder: document.getElementById('videoPlaceholder'),
    videoOverlay: document.getElementById('videoOverlay'),
    fpsOverlay: document.getElementById('fpsOverlay'),

    // Indicators
    indDrowsy: document.getElementById('indDrowsy'),
    indYawning: document.getElementById('indYawning'),
    indHeadDroop: document.getElementById('indHeadDroop'),

    // Gauge
    gaugeFill: document.getElementById('gaugeFill'),
    gaugeValue: document.getElementById('gaugeValue'),
    levelBadge: document.getElementById('levelBadge'),
    levelBadgeSmall: document.getElementById('levelBadgeSmall'),

    // Metrics
    metricEar: document.getElementById('metricEar'),
    metricMar: document.getElementById('metricMar'),
    metricPitch: document.getElementById('metricPitch'),
    metricBlink: document.getElementById('metricBlink'),
    metricEarStatus: document.getElementById('metricEarStatus'),
    metricMarStatus: document.getElementById('metricMarStatus'),
    metricPitchStatus: document.getElementById('metricPitchStatus'),
    metricBlinkStatus: document.getElementById('metricBlinkStatus'),

    // Stats
    statDuration: document.getElementById('statDuration'),
    statBlinks: document.getElementById('statBlinks'),
    statYawns: document.getElementById('statYawns'),
    statAlerts: document.getElementById('statAlerts'),

    // Charts
    fatigueChart: document.getElementById('fatigueChart'),
    componentChart: document.getElementById('componentChart'),

    // Alert log
    alertLog: document.getElementById('alertLog'),
    alertCountBadge: document.getElementById('alertCountBadge'),
};


// ═══════════════════════════════════════════════════
// Charts Setup
// ═══════════════════════════════════════════════════

// Fatigue history line chart
const fatigueChartCtx = DOM.fatigueChart.getContext('2d');
const fatigueChart = new Chart(fatigueChartCtx, {
    type: 'line',
    data: {
        labels: [],
        datasets: [{
            label: 'Fatigue Index',
            data: [],
            borderColor: '#6366f1',
            backgroundColor: 'rgba(99, 102, 241, 0.1)',
            borderWidth: 2,
            fill: true,
            tension: 0.4,
            pointRadius: 0,
            pointHitRadius: 10,
        }]
    },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: { duration: 0 },
        scales: {
            x: {
                display: false,
            },
            y: {
                min: 0,
                max: 100,
                grid: {
                    color: 'rgba(255, 255, 255, 0.04)',
                    drawBorder: false,
                },
                ticks: {
                    color: 'rgba(255, 255, 255, 0.3)',
                    font: { family: 'JetBrains Mono', size: 10 },
                    stepSize: 25,
                },
            },
        },
        plugins: {
            legend: { display: false },
            tooltip: {
                backgroundColor: 'rgba(17, 24, 39, 0.9)',
                titleFont: { family: 'Inter' },
                bodyFont: { family: 'JetBrains Mono' },
                borderColor: 'rgba(255, 255, 255, 0.1)',
                borderWidth: 1,
                cornerRadius: 8,
            },
        },
    },
});

// Component breakdown bar chart
const componentChartCtx = DOM.componentChart.getContext('2d');
const componentChart = new Chart(componentChartCtx, {
    type: 'bar',
    data: {
        labels: ['Eyes', 'Yawn', 'Head', 'Blink'],
        datasets: [{
            data: [0, 0, 0, 0],
            backgroundColor: [
                'rgba(64, 196, 255, 0.7)',
                'rgba(99, 102, 241, 0.7)',
                'rgba(255, 145, 0, 0.7)',
                'rgba(0, 230, 118, 0.7)',
            ],
            borderColor: [
                '#40c4ff',
                '#6366f1',
                '#ff9100',
                '#00e676',
            ],
            borderWidth: 1,
            borderRadius: 6,
            barThickness: 30,
        }]
    },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        indexAxis: 'y',
        animation: { duration: 200 },
        scales: {
            x: {
                min: 0,
                max: 100,
                grid: {
                    color: 'rgba(255, 255, 255, 0.04)',
                    drawBorder: false,
                },
                ticks: {
                    color: 'rgba(255, 255, 255, 0.3)',
                    font: { family: 'JetBrains Mono', size: 10 },
                },
            },
            y: {
                grid: { display: false },
                ticks: {
                    color: 'rgba(255, 255, 255, 0.5)',
                    font: { family: 'Inter', size: 11, weight: '500' },
                },
            },
        },
        plugins: {
            legend: { display: false },
        },
    },
});


// ═══════════════════════════════════════════════════
// Monitoring Controls
// ═══════════════════════════════════════════════════

async function startMonitoring() {
    DOM.btnStart.disabled = true;
    DOM.btnStart.textContent = '⏳ Starting...';

    try {
        const response = await fetch('/api/start', { method: 'POST' });
        const data = await response.json();

        if (data.status === 'started' || data.status === 'already_running') {
            state.monitoring = true;
            state.startTime = Date.now();

            // Update UI
            DOM.btnStart.classList.add('hidden');
            DOM.btnStop.classList.remove('hidden');
            DOM.btnDismiss.classList.remove('hidden');
            DOM.statusDot.classList.add('active');
            DOM.statusText.textContent = 'Monitoring';
            DOM.videoPlaceholder.classList.add('hidden');
            DOM.videoFeed.classList.remove('hidden');
            DOM.videoOverlay.classList.remove('hidden');
            DOM.videoFeed.src = '/video_feed?' + Date.now();

            // Start duration counter
            state.durationInterval = setInterval(updateDuration, 1000);

            // Connect WebSocket
            connectSocket();
        } else {
            alert('Failed to start: ' + (data.message || 'Unknown error'));
        }
    } catch (err) {
        alert('Error: ' + err.message);
    }

    DOM.btnStart.disabled = false;
    DOM.btnStart.textContent = '▶ Start';
}

async function stopMonitoring() {
    try {
        await fetch('/api/stop', { method: 'POST' });
    } catch (err) {
        console.error('Stop error:', err);
    }

    state.monitoring = false;
    clearInterval(state.durationInterval);

    // Update UI
    DOM.btnStart.classList.remove('hidden');
    DOM.btnStop.classList.add('hidden');
    DOM.btnDismiss.classList.add('hidden');
    DOM.statusDot.classList.remove('active');
    DOM.statusText.textContent = 'Offline';
    DOM.videoFeed.classList.add('hidden');
    DOM.videoOverlay.classList.add('hidden');
    DOM.videoPlaceholder.classList.remove('hidden');
    DOM.videoFeed.src = '';

    if (state.socket) {
        state.socket.disconnect();
        state.socket = null;
    }

    // Reset gauge
    updateGauge(0, 'alert', '#00e676');
}

async function dismissAlert() {
    try {
        await fetch('/api/dismiss', { method: 'POST' });
    } catch (err) {
        console.error('Dismiss error:', err);
    }
}


// ═══════════════════════════════════════════════════
// WebSocket Connection
// ═══════════════════════════════════════════════════

function connectSocket() {
    state.socket = io();

    state.socket.on('connect', () => {
        console.log('🔌 WebSocket connected');
    });

    state.socket.on('fatigue_update', (data) => {
        if (!data.face_detected && data.face_detected !== undefined) {
            DOM.statusText.textContent = 'No Face';
            DOM.fpsOverlay.textContent = `${data.fps || '--'} FPS`;
            DOM.fpsBadge.textContent = `${data.fps || 0} FPS`;
            return;
        }

        updateDashboard(data);
    });

    state.socket.on('disconnect', () => {
        console.log('🔌 WebSocket disconnected');
    });
}


// ═══════════════════════════════════════════════════
// Dashboard Update
// ═══════════════════════════════════════════════════

function updateDashboard(data) {
    // Status text
    DOM.statusText.textContent = 'Monitoring';

    // FPS
    DOM.fpsBadge.textContent = `${data.fps} FPS`;
    DOM.fpsOverlay.textContent = `${data.fps} FPS`;

    // Gauge
    updateGauge(data.fatigue_index, data.level, data.level_color);

    // Metrics
    DOM.metricEar.textContent = data.ear.toFixed(3);
    DOM.metricMar.textContent = data.mar.toFixed(3);
    DOM.metricPitch.textContent = `${data.pitch.toFixed(1)}°`;
    DOM.metricBlink.textContent = `${data.blink_rate}/m`;

    // Metric statuses
    updateMetricStatus(DOM.metricEarStatus, data.is_drowsy, 'Drowsy', 'Open');
    updateMetricStatus(DOM.metricMarStatus, data.is_yawning, 'Yawning', 'Normal');
    updateMetricStatus(DOM.metricPitchStatus, data.is_head_drooping, 'Drooping', 'Normal');

    const blinkNormal = data.blink_rate >= 10 && data.blink_rate <= 25;
    updateMetricStatus(DOM.metricBlinkStatus, !blinkNormal && data.blink_rate > 0, 'Abnormal', 'Normal');

    // Indicators
    toggleIndicator(DOM.indDrowsy, data.is_drowsy);
    toggleIndicator(DOM.indYawning, data.is_yawning);
    toggleIndicator(DOM.indHeadDroop, data.is_head_drooping);

    // Stats
    DOM.statBlinks.textContent = data.blink_count;
    DOM.statYawns.textContent = data.yawn_count;
    DOM.statAlerts.textContent = data.total_alerts;

    // Fatigue history chart
    state.fatigueHistory.push(data.fatigue_index);
    if (state.fatigueHistory.length > state.historyMaxLen) {
        state.fatigueHistory.shift();
    }
    updateFatigueChart();

    // Component chart
    if (data.components) {
        componentChart.data.datasets[0].data = [
            data.components.eye,
            data.components.yawn,
            data.components.head,
            data.components.blink,
        ];
        componentChart.update();
    }

    // Dismiss button visibility
    if (data.alert_level > 0) {
        DOM.btnDismiss.classList.remove('hidden');
    }

    // Alert log
    if (data.alert_triggered) {
        addAlertEntry(data.alert_type || 'unknown');
    }
}


// ═══════════════════════════════════════════════════
// UI Helpers
// ═══════════════════════════════════════════════════

function updateGauge(value, level, color) {
    const maxOffset = 236;  // SVG path length
    const offset = maxOffset - (value / 100) * maxOffset;

    DOM.gaugeFill.style.strokeDashoffset = offset;
    DOM.gaugeFill.style.stroke = color;
    DOM.gaugeValue.textContent = Math.round(value);

    // Level badge
    const levelLabels = {
        'alert': '✅ ALERT',
        'mild': '⚠️ MILD',
        'moderate': '🟠 MODERATE',
        'severe': '🔴 SEVERE',
    };
    DOM.levelBadge.textContent = levelLabels[level] || level;
    DOM.levelBadge.className = `fatigue-level-badge level-${level}`;
    DOM.levelBadgeSmall.textContent = level.toUpperCase();

    // Dynamic chart color
    fatigueChart.data.datasets[0].borderColor = color;
    fatigueChart.data.datasets[0].backgroundColor = color.replace(')', ', 0.1)').replace('rgb', 'rgba');
}

function updateMetricStatus(el, isActive, activeText, normalText) {
    if (isActive) {
        el.textContent = activeText;
        el.className = 'metric-status status-danger';
    } else {
        el.textContent = normalText;
        el.className = 'metric-status status-normal';
    }
}

function toggleIndicator(el, active) {
    if (active) {
        el.classList.add('active');
    } else {
        el.classList.remove('active');
    }
}

function updateFatigueChart() {
    const labels = state.fatigueHistory.map((_, i) => i);
    fatigueChart.data.labels = labels;
    fatigueChart.data.datasets[0].data = state.fatigueHistory;
    fatigueChart.update();
}

function updateDuration() {
    if (!state.startTime) return;
    const elapsed = Math.floor((Date.now() - state.startTime) / 1000);
    const mins = Math.floor(elapsed / 60).toString().padStart(2, '0');
    const secs = (elapsed % 60).toString().padStart(2, '0');
    DOM.statDuration.textContent = `${mins}:${secs}`;
}

let alertCounter = 0;

function addAlertEntry(level) {
    alertCounter++;
    DOM.alertCountBadge.textContent = alertCounter;

    // Remove empty message
    const emptyMsg = DOM.alertLog.querySelector('.alert-empty');
    if (emptyMsg) emptyMsg.remove();

    const time = new Date().toLocaleTimeString('en-US', { hour12: false });
    const messages = {
        'mild': '⚠️ Mild fatigue detected — short beep alert',
        'moderate': '🔊 Moderate fatigue — alarm activated',
        'severe': '🚨 SEVERE fatigue — alarm + SMS alert triggered',
    };

    const entry = document.createElement('div');
    entry.className = `alert-entry ${level}`;
    entry.innerHTML = `
        <span class="alert-time">${time}</span>
        <span class="alert-msg">${messages[level] || `Alert: ${level}`}</span>
    `;

    DOM.alertLog.insertBefore(entry, DOM.alertLog.firstChild);

    // Limit log entries
    while (DOM.alertLog.children.length > 30) {
        DOM.alertLog.removeChild(DOM.alertLog.lastChild);
    }
}


// ═══════════════════════════════════════════════════
// Keyboard Shortcuts
// ═══════════════════════════════════════════════════

document.addEventListener('keydown', (e) => {
    if (e.key === 's' && !e.ctrlKey && !e.metaKey) {
        if (!state.monitoring) startMonitoring();
    }
    if (e.key === 'q' || e.key === 'Escape') {
        if (state.monitoring) stopMonitoring();
    }
    if (e.key === 'd') {
        dismissAlert();
    }
});
