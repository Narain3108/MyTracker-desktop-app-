import subprocess
import time
import json
import os
import sys
import psutil
from datetime import datetime
from plyer import notification
from data_handler import DataHandler

# Try importing DBus/GLib for GNOME support, but don't fail if missing (e.g. on pure Hyprland without these libs)
try:
    import dbus
    import gi
    gi.require_version('Gtk', '3.0')
    from gi.repository import Gtk, Gdk, GLib
    GNOME_SUPPORT = True
except ImportError:
    GNOME_SUPPORT = False

class BaseTracker:
    def __init__(self):
        self.data_handler = DataHandler()
        self.current_app = None
        self.current_title = None
        self.app_start_time = None
        self.screen_on = True
        self.screen_start_time = datetime.now()
        settings = self.data_handler.get_settings()
        self.check_interval = settings.get('tracking_interval', 5)
        self.idle_threshold = settings.get('idle_threshold', 300)

    def get_active_window(self):
        raise NotImplementedError

    def is_screen_on(self):
        # Default True if can't determine
        return True

    def get_idle_time(self):
        # Default 0 if can't determine
        return 0

    def check_app_limits(self, app_name, duration):
        limits = self.data_handler.get_app_limits()
        if app_name in limits and duration >= limits[app_name] * 60:
            try:
                notification.notify(
                    title="Time Limit Exceeded",
                    message=f"{app_name} has reached its time limit",
                    timeout=10
                )
            except Exception as e:
                print(f"Notification failed: {e}")

    def track_battery(self):
        try:
            battery = psutil.sensors_battery()
            if battery:
                self.data_handler.save_battery_log(
                    level=battery.percent,
                    plugged=battery.power_plugged,
                    status="Charging" if battery.power_plugged else "Discharging"
                )
        except Exception as e:
            print(f"Battery tracking error: {e}")

    def track(self):
        print(f"Starting {self.__class__.__name__}...")
        while True:
            try:
                self.check_state()
                self.track_battery()
                time.sleep(self.check_interval)
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"Tracking error: {e}")
                time.sleep(5)

    def check_state(self):
        now = datetime.now()
        screen_on = self.is_screen_on()
        idle_time = self.get_idle_time()

        # Handle screen time
        if screen_on and idle_time < self.idle_threshold:
            if not self.screen_on:
                self.screen_on = True
                self.screen_start_time = now
        elif self.screen_on:
            self.screen_on = False
            if self.screen_start_time:
                duration = (now - self.screen_start_time).total_seconds()
                if duration > 0:
                    self.data_handler.save_screen_time(
                        self.screen_start_time, now, duration)

        # Handle app tracking
        if screen_on and idle_time < self.idle_threshold:
            title, app_name = self.get_active_window()
            
            # Normalize app name if possible
            if not app_name:
                app_name = "Unknown"
                
            if app_name != self.current_app:
                if self.current_app and self.app_start_time:
                    duration = (now - self.app_start_time).total_seconds()
                    if duration > 0:
                        self.data_handler.save_app_usage(
                            self.current_app, 
                            self.current_title,
                            self.app_start_time, 
                            now, 
                            duration)
                        self.check_app_limits(self.current_app, duration)
                
                self.current_app = app_name
                self.current_title = title
                self.app_start_time = now
        elif self.current_app:
            duration = (now - self.app_start_time).total_seconds()
            if duration > 0:
                self.data_handler.save_app_usage(
                    self.current_app,
                    self.current_title,
                    self.app_start_time,
                    now,
                    duration)
                self.check_app_limits(self.current_app, duration)
            self.current_app = None


class HyprlandTracker(BaseTracker):
    def get_active_window(self):
        try:
            result = subprocess.run(
                ['hyprctl', 'activewindow', '-j'],
                capture_output=True,
                text=True
            )
            if result.returncode == 0:
                data = json.loads(result.stdout)
                # hyprctl returns {} if no window is active
                if not data:
                    return "Desktop", "Hyprland"
                return data.get('title', 'Unknown'), data.get('class', 'Unknown')
        except Exception as e:
            print(f"Hyprland active window error: {e}")
        return "Unknown", "Unknown"

    def get_idle_time(self):
        # Trying hypridle (if user has it installed/setup via ext_idle_notify_v1) is hard without socket.
        # Fallback to simple mouse/keyboard polling via devices? Or strictly rely on screen saver?
        # A lightweight approach is checking if 'hyprlock' is running or checking 'w' idle.
        # For now, returning 0 unless we implement a dedicated idle listener (complex).
        # Alternative: use 'w' command or 'who -u' to check idle, but that's TTY idle.
        return 0 


class GnomeTracker(BaseTracker):
    def __init__(self):
        super().__init__()
        if not GNOME_SUPPORT:
            raise RuntimeError("GNOME dependencies (dbus-python, pygobject) not available")
        self.setup_dbus()
        self.setup_gtk()

    def setup_dbus(self):
        try:
            self.session_bus = dbus.SessionBus()
            self.screensaver = self.session_bus.get_object(
                'org.gnome.ScreenSaver',
                '/org/gnome/ScreenSaver')
            self.screensaver_iface = dbus.Interface(
                self.screensaver,
                'org.gnome.ScreenSaver')
        except Exception as e:
            print(f"DBus setup failed: {e}")
            self.screensaver_iface = None

    def setup_gtk(self):
        self.display = Gdk.Display.get_default()
        if not self.display:
            # Not fatal if just tracking idle via dbus, but useful for window fallback
            print("Warning: Could not connect to GDK display")

    def get_active_window(self):
        try:
            # Try GNOME Shell Extension
            result = subprocess.run([
                'gdbus', 'call', '--session',
                '--dest=org.gnome.Shell',
                '--object-path=/org/gnome/Shell/Extensions/WindowsExt',
                '--method=org.gnome.Shell.Extensions.WindowsExt.GetActiveWindow'
            ], capture_output=True, text=True, timeout=1)
            
            if result.returncode == 0:
                parts = result.stdout.strip().strip('()').split(', ')
                if len(parts) >= 3:
                    return parts[2].strip("'"), parts[1].strip("'")
        except:
            pass

        # Fallback to GTK
        try:
            if self.display:
                window = self.display.get_focus_window()
                if window:
                    app_name = window.get_application().get_application_id() or "Unknown"
                    title = window.get_title() or "Unknown"
                    return title, app_name
        except:
            pass
            
        return "Unknown", "Unknown"

    def is_screen_on(self):
        if self.screensaver_iface:
            try:
                return not bool(self.screensaver_iface.GetActive())
            except:
                pass
        return True

    def get_idle_time(self):
        if self.screensaver_iface:
            try:
                return int(self.screensaver_iface.GetActiveTime()) / 1000
            except:
                pass
        return 0


def get_tracker():
    desktop = os.environ.get('XDG_CURRENT_DESKTOP', '').lower()
    print(f"Detected Desktop Environment: {desktop}")
    
    if 'hyprland' in desktop:
        return HyprlandTracker()
    elif 'gnome' in desktop or 'ubuntu' in desktop:
        return GnomeTracker()
    else:
        # Fallback, try Gnome if strictly requested or Hyprland if preferred?
        # Defaulting to HyprlandTracker as "Generic Wayland" via hyprctl might work if they have it
        # But safest is likely to error out or try generic.
        # Let's return HyprlandTracker if 'wayland' is involved and not gnome
        print("Unknown environment, defaulting to HyprlandTracker")
        return HyprlandTracker()

if __name__ == "__main__":
    tracker = get_tracker()
    tracker.track()