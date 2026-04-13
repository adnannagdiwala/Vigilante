# 🚗 Vigilant — Smart Driver Fatigue Detection & Alert System

A real-time computer vision system that monitors a driver via webcam, detects drowsiness through **eye closure**, **yawning**, and **head position analysis**, and triggers **escalating alerts** to prevent accidents.

![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=flat&logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-4.8+-5C3EE8?style=flat&logo=opencv&logoColor=white)
![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10+-00A67E?style=flat)
![Flask](https://img.shields.io/badge/Flask-3.0+-000000?style=flat&logo=flask&logoColor=white)

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 👁️ **Eye Closure Detection** | EAR (Eye Aspect Ratio) algorithm to detect drowsiness |
| 🥱 **Yawn Detection** | MAR (Mouth Aspect Ratio) to detect yawning |
| 🔄 **Head Pose Estimation** | Detects head drooping and looking away |
| 🧠 **Multi-Factor Fatigue Score** | Weighted combination (0–100) of all detection signals |
| 📊 **Real-Time Dashboard** | Live video feed, gauges, charts, and metrics |
| 🔊 **Escalating Alerts** | Beep → Alarm → SMS (3 severity levels) |
| 📱 **SMS Notifications** | Twilio integration for emergency alerts |
| 🗺️ **GPS Rest Stops** | Find nearby rest stops via Google Maps / OpenStreetMap |

---

## 🏗️ Architecture

```
Camera → Face Detection → Landmark Extraction → Feature Analysis
         (MediaPipe)       (478 landmarks)       ├── EAR (Eyes)
                                                  ├── MAR (Mouth)
                                                  └── Head Pose
                                                       ↓
                                              Fatigue Scorer (0-100)
                                                       ↓
                                              Alert Manager (3 levels)
                                                       ↓
                                              Dashboard (Flask + WebSocket)
```

---

## 🚀 Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/your-username/Vigilant.git
cd Vigilant
pip install -r requirements.txt
```

### 2. Configure (Optional)

Edit `.env` for SMS and GPS features:
```env
TWILIO_ACCOUNT_SID=your_sid
TWILIO_AUTH_TOKEN=your_token
TWILIO_FROM_NUMBER=+1234567890
ALERT_TO_NUMBER=+1234567890
GOOGLE_MAPS_API_KEY=your_key
```

### 3. Run

```bash
python app.py
```

Open your browser → **http://localhost:5000**

Click **Start** to begin monitoring.

---

## 📊 Key Algorithms

### Eye Aspect Ratio (EAR)
```
EAR = (||p2 - p6|| + ||p3 - p5||) / (2 × ||p1 - p4||)
```
- Open eyes → EAR ≈ 0.25–0.35
- Closed eyes → EAR < 0.15

### Mouth Aspect Ratio (MAR)
```
MAR = (||p2 - p8|| + ||p3 - p7|| + ||p4 - p6||) / (2 × ||p1 - p5||)
```
- Mouth closed → MAR ≈ 0.1
- Yawning → MAR > 0.6

### Multi-Factor Fatigue Index
```
Score = 0.45 × Eye + 0.25 × Yawn + 0.20 × Head + 0.10 × Blink
```

---

## 🔊 Alert Levels

| Level | Score | Action |
|-------|-------|--------|
| ✅ Alert | 0–30 | No action |
| ⚠️ Mild | 31–55 | Short beep |
| 🟠 Moderate | 56–75 | Continuous alarm |
| 🔴 Severe | 76–100 | Alarm + SMS alert |

---

## ⚙️ Tech Stack

- **Python 3.9+** — Core language
- **OpenCV** — Video capture & processing
- **MediaPipe** — 478-point facial landmark detection
- **NumPy / SciPy** — Mathematical computations
- **Flask + SocketIO** — Web dashboard & real-time streaming
- **Chart.js** — Interactive charts
- **Pygame** — Audio alerts
- **Twilio** — SMS notifications (optional)

---

## 🧪 Running Tests

```bash
python -m pytest tests/ -v
```

---

## 📁 Project Structure

```
Vigilant/
├── app.py                  # Flask entry point
├── config.py               # All tunable parameters
├── core/                   # Detection engine
│   ├── detector.py         # Face detection (MediaPipe)
│   ├── ear_calculator.py   # Eye Aspect Ratio
│   ├── mar_calculator.py   # Mouth Aspect Ratio
│   ├── head_pose.py        # Head pose estimation
│   ├── fatigue_scorer.py   # Multi-factor scoring
│   └── video_stream.py     # Camera management
├── alerts/                 # Alert system
│   ├── alert_manager.py    # Escalation logic
│   ├── audio_alert.py      # Sound alerts
│   └── sms_alert.py        # SMS via Twilio
├── dashboard/              # Web dashboard
│   └── routes.py           # Flask routes + SocketIO
├── gps/                    # GPS features
│   └── rest_stop_finder.py # Rest stop lookup
├── static/                 # Frontend assets
├── templates/              # HTML templates
└── tests/                  # Unit tests
```

---

## 🎹 Keyboard Shortcuts

| Key | Action |
|-----|--------|
| `S` | Start monitoring |
| `Q` / `Esc` | Stop monitoring |
| `D` | Dismiss current alert |

---

## 📜 License

MIT License — feel free to use for academic projects.

---

Built with ❤️ using Computer Vision & AI
