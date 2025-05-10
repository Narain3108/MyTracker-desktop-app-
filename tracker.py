import subprocess
import time
import dbus
from datetime import datetime
from plyer import notification
from data_handler import DataHandler
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, GLib

class WaylandTracker:
    def __init__(self):
        self.data_handler = DataHandler()
        self.current_app = None
        self.app_start_time = None
        self.screen_on = True
        self.screen_start_time = datetime.now()
        settings = self.data_handler.get_settings()
        self.check_interval = settings.get('tracking_interval', 5)
        self.idle_threshold = settings.get('idle_threshold', 300)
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
            raise RuntimeError("Could not connect to display")

    def get_active_window(self):
        try:
            # Debugging output
            print("Attempting to get active window...")
            result = subprocess.run([
                'gdbus', 'call', '--session',
                '--dest=org.gnome.Shell',
                '--object-path=/org/gnome/Shell/Extensions/WindowsExt',
                '--method=org.gnome.Shell.Extensions.WindowsExt.GetActiveWindow'
            ], capture_output=True, text=True, timeout=2)
            print(f"Command output: {result.stdout}")
            
            if result.returncode == 0:
                # Parse output: (window_id, app_id, window_title)
                parts = result.stdout.strip().strip('()').split(', ')
                if len(parts) >= 3:
                    return parts[2].strip("'"), parts[1].strip("'")
        except Exception as e:
            print(f"Error in get_active_window: {e}")

        # Fallback to GTK method
        try:
            window = self.display.get_focus_window()
            if window:
                app_name = window.get_application().get_application_id() or "Unknown"
                title = window.get_title() or "Unknown"
                return title, app_name
        except Exception as e:
            print(f"Window info error: {e}")

        return "Unknown", "Unknown"

    def is_screen_on(self):
        if self.screensaver_iface:
            try:
                return not bool(self.screensaver_iface.GetActive())
            except:
                pass
        
        # Fallback method
        try:
            result = subprocess.run(
                ['dbus-send', '--session', '--print-reply',
                 '--dest=org.gnome.ScreenSaver',
                 '/org/gnome/ScreenSaver',
                 'org.gnome.ScreenSaver.GetActive'],
                capture_output=True, text=True)
            return "false" in result.stdout.lower()
        except:
            return True

    def get_idle_time(self):
        if self.screensaver_iface:
            try:
                return int(self.screensaver_iface.GetActiveTime()) / 1000
            except:
                pass
        
        # Fallback method
        try:
            result = subprocess.run(
                ['dbus-send', '--session', '--print-reply',
                 '--dest=org.gnome.ScreenSaver',
                 '/org/gnome/ScreenSaver',
                 'org.gnome.ScreenSaver.GetActiveTime'],
                capture_output=True, text=True)
            return int(result.stdout.strip()) / 1000
        except:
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

    def track(self):
        while True:
            try:
                self.check_state()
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

if __name__ == "__main__":
    tracker = WaylandTracker()
    tracker.track()