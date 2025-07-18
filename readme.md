# MyTracker Desktop App

**MyTracker** is a Python-based Linux desktop application that helps monitor your daily computer activity. It tracks which applications are being actively used, visualizes usage data, and notifies you when app usage exceeds specified time limits.

> 🎯 Ideal for productivity, screen-time awareness, parental control, and digital well-being.

---

## 🚀 Features

- ⏱️ **Real-Time Activity Tracking**
- 📊 **Graphical Usage Dashboard**
- 🔔 **Custom Time Limit Notifications**
- 💾 **Data Stored Locally (SQLite + CSV via pandas)**
- 🧠 **Lightweight PyQt5 GUI**
- 💬 **Desktop Notifications (via `plyer`)**

---

## 🖥️ Screenshots

*(Add screenshots here of dashboard, graphs, alerts, etc.)*

---

## 🛠️ Installation & Setup

### ✅ Step 1: Clone the Repository

```bash
git clone https://github.com/yourusername/mytracker.git
cd mytracker



2. Create a Python Virtual Environment

python3 -m venv venv
source venv/bin/activate


For Ubuntu/Debian:

sudo apt update
sudo apt install python3-gi gir1.2-gtk-3.0 dbus-python


For Fedora:


sudo dnf install python3-gobject gtk3 dbus-python


Run the Application
Make sure you’re in the project folder and your virtual environment is activated:


python main.py


Add MyTracker to System Launcher (Optional)
You can add MyTracker to your desktop environment’s application menu for easy access.

Step 1: Create a Desktop File


nano ~/.local/share/applications/MyTracker.desktop

[Desktop Entry]
Name=MyTracker
Comment=Track your app usage and screen time
Exec=python3 /full/path/to/main.py
Icon=/full/path/to/icon.png
Terminal=false
Type=Application
Categories=Utility;




Step 2: Make It Executable

chmod +x ~/.local/share/applications/MyTracker.desktop
Now, you can launch MyTracker from your app launcher just like any native app.


