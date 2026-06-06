import json
import os
from datetime import datetime, timedelta
import pandas as pd

class DataHandler:
    def __init__(self):
        self.data_dir = os.path.expanduser('~/.config/screentime_tracker')
        os.makedirs(self.data_dir, exist_ok=True)
        self.data_file = os.path.join(self.data_dir, 'usage_data.json')
        self.config_file = os.path.join(self.data_dir, 'config.json')
        self._init_files()

    def _init_files(self):
        default_data = {
            "app_usage": [],
            "screen_time": [],
            "battery_logs": [],
            "version": 4  # Hyprland + Battery support
        }
        default_config = {
            "app_limits": {},
            "settings": {
                "dark_mode": False,
                "tracking_interval": 5,
                "idle_threshold": 300
            }
        }

        if not os.path.exists(self.data_file) or os.path.getsize(self.data_file) == 0:
            with open(self.data_file, 'w') as f:
                json.dump(default_data, f, indent=2)

        if not os.path.exists(self.config_file) or os.path.getsize(self.config_file) == 0:
            with open(self.config_file, 'w') as f:
                json.dump(default_config, f, indent=2)

    def _load_data_file(self):
        try:
            with open(self.data_file, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            self._init_files()
            return self._load_data_file()

    def _load_config_file(self):
        try:
            with open(self.config_file, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            self._init_files()
            return self._load_config_file()

    def save_app_usage(self, app_name, window_title, start_time, end_time, duration):
        data = self._load_data_file()
        entry = {
            "date": datetime.now().strftime('%Y-%m-%d'),
            "app_name": app_name,
            "window_title": window_title,
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "duration": duration
        }
        data['app_usage'].append(entry)
        with open(self.data_file, 'w') as f:
            json.dump(data, f, indent=2)

    def save_screen_time(self, start_time, end_time, duration):
        data = self._load_data_file()
        entry = {
            "date": datetime.now().strftime('%Y-%m-%d'),
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "duration": duration
        }
        data['screen_time'].append(entry)
        with open(self.data_file, 'w') as f:
            json.dump(data, f, indent=2)

    def save_battery_log(self, level, plugged, status):
        data = self._load_data_file()
        # Ensure key exists for older versions
        if 'battery_logs' not in data:
            data['battery_logs'] = []
            
        entry = {
            "timestamp": datetime.now().isoformat(),
            "level": level,
            "plugged": plugged,
            "status": status
        }
        data['battery_logs'].append(entry)
        
        # Keep logs manageable (last 7 days approx, assuming 5 min interval = ~2000 entries)
        if len(data['battery_logs']) > 3000:
            data['battery_logs'] = data['battery_logs'][-3000:]
            
        with open(self.data_file, 'w') as f:
            json.dump(data, f, indent=2)

    def get_battery_logs(self, period='day'):
        data = self._load_data_file()
        if 'battery_logs' not in data:
            return pd.DataFrame(columns=['timestamp', 'level', 'plugged', 'status'])
            
        df = pd.DataFrame(data['battery_logs'])
        if df.empty:
            return pd.DataFrame(columns=['timestamp', 'level', 'plugged', 'status'])
            
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        if period != 'all':
            cutoff = {
                'day': timedelta(days=1),
                'week': timedelta(weeks=1),
                'month': timedelta(days=30),
            }.get(period, timedelta(days=1))
            
            df = df[df['timestamp'] >= (datetime.now() - cutoff)]
            
        return df

    def get_app_usage(self, period='day'):
        data = self._load_data_file()
        df = pd.DataFrame(data['app_usage'])
        if df.empty:
            return pd.DataFrame(columns=['date', 'app_name', 'duration'])
        
        df['date'] = pd.to_datetime(df['date'])
        df['duration'] = pd.to_numeric(df['duration'])
        
        if period != 'all':
            cutoff = {
                'day': timedelta(days=1),
                'week': timedelta(weeks=1),
                'month': timedelta(days=30),
                'year': timedelta(days=365)
            }.get(period, timedelta(days=1))
            
            df = df[df['date'] >= (datetime.now() - cutoff)]
        
        return df

    def get_screen_time(self, period='day'):
        data = self._load_data_file()
        df = pd.DataFrame(data['screen_time'])
        if df.empty:
            return pd.DataFrame(columns=['date', 'duration'])
        
        df['date'] = pd.to_datetime(df['date'])
        df['duration'] = pd.to_numeric(df['duration'])
        
        if period != 'all':
            cutoff = {
                'day': timedelta(days=1),
                'week': timedelta(weeks=1),
                'month': timedelta(days=30),
                'year': timedelta(days=365)
            }.get(period, timedelta(days=1))
            
            df = df[df['date'] >= (datetime.now() - cutoff)]
        
        return df

    def get_app_limits(self):
        config = self._load_config_file()
        return config.get('app_limits', {})

    def set_app_limit(self, app_name, limit):
        config = self._load_config_file()
        config['app_limits'][app_name] = limit
        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)

    def get_settings(self):
        return self._load_config_file().get('settings', {})

    def update_settings(self, settings):
        config = self._load_config_file()
        config['settings'] = settings
        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)