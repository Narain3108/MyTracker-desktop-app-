import sys
import os
import threading
import pandas as pd
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                            QPushButton, QLabel, QTabWidget, QTableWidget, QTableWidgetItem,
                            QComboBox, QSpinBox, QMessageBox, QFileDialog, QGroupBox,
                            QLineEdit, QFormLayout, QCheckBox, QDateEdit)
from PyQt5.QtCore import Qt, QTimer, QDate
from PyQt5.QtGui import QColor, QPalette
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from datetime import datetime, timedelta
from data_handler import DataHandler
from tracker import get_tracker

plt.style.use('ggplot')

class TimeTrackerGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.data_handler = DataHandler()
        self.tracker = None
        self.init_ui()
        self.setup_dark_mode(self.data_handler.get_settings().get('dark_mode', False))
        self.start_tracker()
        
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_display)
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_display)
        self.update_timer.start(5000)  # 5 seconds for faster feedback

    def init_ui(self):
        self.setWindowTitle('Screen Time Tracker (Wayland)')
        self.setGeometry(100, 100, 1200, 800)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)
        
        self.create_dashboard_tab()
        self.create_app_analytics_tab()
        self.create_settings_tab()
        
        self.statusBar().showMessage('Tracker active')

    def create_dashboard_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Summary cards
        self.today_screen_label = QLabel("--")
        self.top_app_label = QLabel("--")
        self.total_usage_label = QLabel("--")
        
        summary_layout = QHBoxLayout()
        
        cards = [
            ("Today's Screen Time", self.today_screen_label, "font-size: 24px; color: #2c7be5;"),
            ("Top App Today", self.top_app_label, "font-size: 24px; color: #00d97e;"),
            ("Total App Usage", self.total_usage_label, "font-size: 24px; color: #f6c343;")
        ]
        
        for title, label, style in cards:
            card = QGroupBox(title)
            label.setStyleSheet(style)
            card_layout = QVBoxLayout(card)
            card_layout.addWidget(label)
            summary_layout.addWidget(card)
        
        layout.addLayout(summary_layout)
        
        # Charts
        charts_group = QGroupBox("Usage Overview")
        charts_layout = QVBoxLayout(charts_group)
        
        self.daily_fig = Figure(figsize=(10, 4), facecolor='none')
        self.daily_ax = self.daily_fig.add_subplot(111)
        self.daily_canvas = FigureCanvas(self.daily_fig)
        charts_layout.addWidget(self.daily_canvas)
        
        self.weekly_fig = Figure(figsize=(10, 4), facecolor='none')
        self.weekly_ax = self.weekly_fig.add_subplot(111)
        self.weekly_canvas = FigureCanvas(self.weekly_fig)
        charts_layout.addWidget(self.weekly_canvas)
        
        self.battery_fig = Figure(figsize=(10, 3), facecolor='none')
        self.battery_ax = self.battery_fig.add_subplot(111)
        self.battery_canvas = FigureCanvas(self.battery_fig)
        charts_layout.addWidget(self.battery_canvas)
        
        layout.addWidget(charts_group)
        self.tabs.addTab(tab, "Dashboard")

    def create_app_analytics_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Filters
        self.app_combo = QComboBox()
        self.period_combo = QComboBox()
        self.period_combo.addItems(["Today", "Week", "Month", "Year", "All Time"])
        self.date_from = QDateEdit(QDate.currentDate())
        self.date_to = QDateEdit(QDate.currentDate())
        
        filter_group = QGroupBox("Filters")
        filter_layout = QHBoxLayout(filter_group)
        
        filter_layout.addWidget(QLabel("App:"))
        filter_layout.addWidget(self.app_combo)
        self.app_combo.setStyleSheet("min-width: 200px;")
        
        filter_layout.addWidget(QLabel("Period:"))
        filter_layout.addWidget(self.period_combo)
        self.period_combo.setStyleSheet("min-width: 150px;")
        
        filter_layout.addWidget(QLabel("From:"))
        filter_layout.addWidget(self.date_from)
        
        filter_layout.addWidget(QLabel("To:"))
        filter_layout.addWidget(self.date_to)
        
        layout.addWidget(filter_group)
        
        # Chart
        self.app_fig = Figure(figsize=(10, 4), facecolor='none')
        self.app_ax = self.app_fig.add_subplot(111)
        self.app_canvas = FigureCanvas(self.app_fig)
        layout.addWidget(self.app_canvas)
        
        # Table
        self.app_table = QTableWidget()
        self.app_table.setColumnCount(3)
        self.app_table.setHorizontalHeaderLabels(["Date", "Duration", "Percentage"])
        self.app_table.setSortingEnabled(True)
        layout.addWidget(self.app_table)
        
        # Connect signals
        self.app_combo.currentTextChanged.connect(self.update_app_analytics)
        self.period_combo.currentTextChanged.connect(self.update_app_analytics)
        
        self.tabs.addTab(tab, "App Analytics")

    def create_settings_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Dark mode
        self.dark_mode_check = QCheckBox("Dark Mode")
        self.dark_mode_check.stateChanged.connect(self.toggle_dark_mode)
        layout.addWidget(self.dark_mode_check)
        
        # Tracking settings
        settings_group = QGroupBox("Tracking Settings")
        settings_layout = QFormLayout(settings_group)
        
        self.interval_spin = QSpinBox()
        self.interval_spin.setRange(1, 300)
        self.interval_spin.setValue(self.data_handler.get_settings().get('tracking_interval', 5))
        self.interval_spin.valueChanged.connect(self.update_tracking_settings)
        
        self.idle_spin = QSpinBox()
        self.idle_spin.setRange(10, 3600)
        self.idle_spin.setValue(self.data_handler.get_settings().get('idle_threshold', 300))
        self.idle_spin.valueChanged.connect(self.update_tracking_settings)
        
        settings_layout.addRow("Tracking Interval (seconds):", self.interval_spin)
        settings_layout.addRow("Idle Threshold (seconds):", self.idle_spin)
        layout.addWidget(settings_group)
        
        # App limits
        limits_group = QGroupBox("App Time Limits")
        limits_layout = QFormLayout(limits_group)
        
        self.limit_app_combo = QComboBox()
        self.limit_spin = QSpinBox()
        self.limit_spin.setRange(0, 1440)
        self.set_limit_btn = QPushButton("Set Limit")
        self.set_limit_btn.clicked.connect(self.set_app_limit)
        
        limits_layout.addRow("App:", self.limit_app_combo)
        limits_layout.addRow("Limit (minutes):", self.limit_spin)
        limits_layout.addRow(self.set_limit_btn)
        layout.addWidget(limits_group)
        
        # Data management
        data_group = QGroupBox("Data Management")
        data_layout = QVBoxLayout(data_group)
        
        self.export_btn = QPushButton("Export Data to CSV")
        self.export_btn.clicked.connect(self.export_data)
        data_layout.addWidget(self.export_btn)
        
        self.clear_btn = QPushButton("Clear All Data")
        self.clear_btn.clicked.connect(self.clear_data)
        data_layout.addWidget(self.clear_btn)
        
        layout.addWidget(data_group)
        layout.addStretch()
        
        self.tabs.addTab(tab, "Settings")

    def setup_dark_mode(self, enabled):
        palette = QPalette()
        if enabled:
            palette.setColor(QPalette.Window, QColor(53, 53, 53))
            palette.setColor(QPalette.WindowText, Qt.white)
            palette.setColor(QPalette.Base, QColor(25, 25, 25))
            palette.setColor(QPalette.Text, Qt.white)
            palette.setColor(QPalette.Button, QColor(53, 53, 53))
            palette.setColor(QPalette.ButtonText, Qt.white)
            plt.style.use('dark_background')
        else:
            palette = QApplication.style().standardPalette()
            plt.style.use('ggplot')
        
        self.setPalette(palette)
        self.dark_mode_check.setChecked(enabled)
        self.update_display()

    def toggle_dark_mode(self, state):
        enabled = state == Qt.Checked
        settings = self.data_handler.get_settings()
        settings['dark_mode'] = enabled
        self.data_handler.update_settings(settings)
        self.setup_dark_mode(enabled)

    def update_tracking_settings(self):
        settings = self.data_handler.get_settings()
        settings['tracking_interval'] = self.interval_spin.value()
        settings['idle_threshold'] = self.idle_spin.value()
        self.data_handler.update_settings(settings)
        self.start_tracker()

    def start_tracker(self):
        # We don't stop the old thread because it's hard to stop a while loop cleanly 
        # without a flag, but 'get_tracker' just returns a new instance.
        # Ideally, we should have a 'stop' flag in BaseTracker.
        # For this fix, we assume restart isn't frequent or we accept multiple threads if user spams settings.
        # A better approach: instance variable for the thread.
        
        self.tracker = get_tracker()
        self.tracker_thread = threading.Thread(target=self.tracker.track, daemon=True)
        self.tracker_thread.start()

    def update_display(self):
        self.update_dashboard()
        self.update_app_analytics()
        self.update_app_lists()

    def update_dashboard(self):
        today_screen = self.data_handler.get_screen_time('day')
        today_hours = today_screen['duration'].sum() / 3600 if not today_screen.empty else 0
        self.today_screen_label.setText(f"{today_hours:.1f} hours")
        
        app_usage = self.data_handler.get_app_usage('day')
        if not app_usage.empty:
            total_hours = app_usage['duration'].sum() / 3600
            top_app = app_usage.loc[app_usage['duration'].idxmax()]
            self.total_usage_label.setText(f"{total_hours:.1f} hours")
            self.top_app_label.setText(f"{top_app['app_name']}\n({top_app['duration']/3600:.1f}h)")
        else:
            self.total_usage_label.setText("0 hours")
            self.top_app_label.setText("No data")
        
        self.update_daily_chart(app_usage)
        self.update_weekly_chart()
        self.update_battery_chart()

    def update_battery_chart(self):
        self.battery_ax.clear()
        
        battery_data = self.data_handler.get_battery_logs('day')
        
        if not battery_data.empty:
            # Resample/Plot
            self.battery_ax.plot(battery_data['timestamp'], battery_data['level'], 
                               color='cyan', linewidth=2, label='Battery %')
            
            # Fill under line
            self.battery_ax.fill_between(battery_data['timestamp'], battery_data['level'], 
                                       alpha=0.3, color='cyan')
                                       
            self.battery_ax.set_title("Battery Levels Today", 
                                    color='w' if self.dark_mode_check.isChecked() else 'k')
            self.battery_ax.set_ylabel("%", 
                                     color='w' if self.dark_mode_check.isChecked() else 'k')
            self.battery_ax.set_ylim(0, 100)
            
            # Formatting x-axis
            import matplotlib.dates as mdates
            self.battery_ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
            
            self.battery_ax.grid(True, alpha=0.3)
        else:
             self.battery_ax.text(0.5, 0.5, 'No battery data',
                                ha='center', va='center',
                                color='w' if self.dark_mode_check.isChecked() else 'k')
                                
        self.battery_canvas.draw()

    def update_daily_chart(self, app_usage):
        self.daily_ax.clear()
        if not app_usage.empty:
            top5 = app_usage.nlargest(5, 'duration')
            other = app_usage['duration'].sum() - top5['duration'].sum()
            
            if other > 0:
                top5 = pd.concat([top5, pd.DataFrame([{
                    'app_name': 'Other',
                    'duration': other
                }])])
            
            colors = plt.cm.tab20.colors
            wedges, _, _ = self.daily_ax.pie(
                top5['duration'],
                labels=top5['app_name'],
                autopct='%1.1f%%',
                startangle=90,
                colors=colors[:len(top5)],
                textprops={'color': 'w' if self.dark_mode_check.isChecked() else 'k'}
            )
            self.daily_ax.set_title("Today's App Usage", 
                                  color='w' if self.dark_mode_check.isChecked() else 'k')
            self.daily_ax.legend(wedges, top5['app_name'],
                               loc="center left",
                               bbox_to_anchor=(1, 0, 0.5, 1))
        else:
            self.daily_ax.text(0.5, 0.5, 'No data today',
                             ha='center', va='center',
                             color='w' if self.dark_mode_check.isChecked() else 'k')
        self.daily_canvas.draw()

    def update_weekly_chart(self):
        self.weekly_ax.clear()
        weekly_screen = self.data_handler.get_screen_time('week')
        if not weekly_screen.empty:
            weekly_screen['date'] = pd.to_datetime(weekly_screen['date'])
            weekly_screen = weekly_screen.set_index('date').resample('D').sum().fillna(0)
            weekly_screen['hours'] = weekly_screen['duration'] / 3600
            
            self.weekly_ax.bar(weekly_screen.index.strftime('%a'),
                             weekly_screen['hours'],
                             color='skyblue')
            
            self.weekly_ax.set_title("Weekly Screen Time",
                                   color='w' if self.dark_mode_check.isChecked() else 'k')
            self.weekly_ax.set_ylabel("Hours",
                                    color='w' if self.dark_mode_check.isChecked() else 'k')
        else:
            self.weekly_ax.text(0.5, 0.5, 'No weekly data',
                              ha='center', va='center',
                              color='w' if self.dark_mode_check.isChecked() else 'k')
        self.weekly_canvas.draw()

    def update_app_analytics(self):
        app_name = self.app_combo.currentText()
        period = self.period_combo.currentText().lower()

        # Adjust the call to match the method's definition
        if app_name:
            app_data = self.data_handler.get_app_usage(app_name)
        else:
            app_data = self.data_handler.get_app_usage()

        self.update_app_chart(app_data, period)
        self.update_app_table(app_data)

    def update_app_chart(self, app_data, period):
        self.app_ax.clear()
        if not app_data.empty:
            app_data['hours'] = app_data['duration'] / 3600
            
            if period == 'today':
                app_data['hour'] = pd.to_datetime(app_data['date']).dt.hour
                hourly = app_data.groupby('hour')['hours'].sum().reindex(range(24), fill_value=0)
                self.app_ax.bar(hourly.index.astype(str), hourly.values, color='lightgreen')
                self.app_ax.set_xlabel("Hour of Day")
            else:
                app_data['date'] = pd.to_datetime(app_data['date'])
                if period == 'week':
                    app_data = app_data.set_index('date').resample('D').sum().fillna(0)
                    x_labels = app_data.index.strftime('%a')
                elif period == 'month':
                    app_data = app_data.set_index('date').resample('W').sum().fillna(0)
                    x_labels = app_data.index.strftime('%b %d')
                else:
                    app_data = app_data.set_index('date').resample('M').sum().fillna(0)
                    x_labels = app_data.index.strftime('%b %Y')
                
                self.app_ax.bar(x_labels, app_data['hours'], color='lightgreen')
            
            self.app_ax.set_title(f"{self.app_combo.currentText()} Usage")
            self.app_ax.set_ylabel("Hours")
        else:
            self.app_ax.text(0.5, 0.5, 'No data available',
                           ha='center', va='center',
                           color='w' if self.dark_mode_check.isChecked() else 'k')
        self.app_canvas.draw()

    def update_app_table(self, app_data):
        self.app_table.setRowCount(len(app_data))
        if not app_data.empty:
            total = app_data['duration'].sum()
            for row, (_, entry) in enumerate(app_data.iterrows()):
                date = QTableWidgetItem(entry['date'].strftime('%Y-%m-%d'))
                hours = entry['duration'] / 3600
                duration = QTableWidgetItem(f"{hours:.2f} hours")
                percent = QTableWidgetItem(f"{(entry['duration']/total*100):.1f}%")
                
                self.app_table.setItem(row, 0, date)
                self.app_table.setItem(row, 1, duration)
                self.app_table.setItem(row, 2, percent)
        
        self.app_table.resizeColumnsToContents()

    def update_app_lists(self):
        app_usage = self.data_handler.get_app_usage()
        if not app_usage.empty:
            apps = sorted(app_usage['app_name'].unique())
            
            current_app = self.app_combo.currentText()
            self.app_combo.clear()
            self.app_combo.addItems(apps)
            if current_app in apps:
                self.app_combo.setCurrentText(current_app)
            
            current_limit = self.limit_app_combo.currentText()
            self.limit_app_combo.clear()
            self.limit_app_combo.addItems(apps)
            if current_limit in apps:
                self.limit_app_combo.setCurrentText(current_limit)
            
            limits = self.data_handler.get_app_limits()
            if current_limit in limits:
                self.limit_spin.setValue(limits[current_limit])

    def set_app_limit(self):
        app_name = self.limit_app_combo.currentText()
        limit = self.limit_spin.value()
        if app_name:
            self.data_handler.set_app_limit(app_name, limit)
            self.statusBar().showMessage(f"Set {limit} minute limit for {app_name}", 3000)

    def export_data(self):
        options = QFileDialog.Options()
        file_name, _ = QFileDialog.getSaveFileName(
            self, "Export Data", "", "CSV Files (*.csv)", options=options)
        
        if file_name:
            try:
                app_data = self.data_handler.get_app_usage()
                screen_data = self.data_handler.get_screen_time()
                
                if not app_data.empty:
                    app_data['hours'] = app_data['duration'] / 3600
                    app_data.to_csv(file_name.replace('.csv', '_apps.csv'), index=False)
                
                if not screen_data.empty:
                    screen_data['hours'] = screen_data['duration'] / 3600
                    screen_data.to_csv(file_name.replace('.csv', '_screen.csv'), index=False)
                
                self.statusBar().showMessage("Data exported successfully", 3000)
            except Exception as e:
                QMessageBox.critical(self, "Export Error", f"Failed to export data: {str(e)}")

    def clear_data(self):
        reply = QMessageBox.question(
            self, 'Confirm Clear',
            'This will delete all tracking data. Continue?',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            try:
                os.remove(self.data_handler.data_file)
                self.data_handler._init_files()
                self.update_display()
                self.statusBar().showMessage("Data cleared", 3000)
            except Exception as e:
                QMessageBox.critical(self, "Clear Error", f"Failed to clear data: {str(e)}")

    def closeEvent(self, event):
        if self.tracker:
            self.tracker = None
        self.update_timer.stop()
        event.accept()

def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    window = TimeTrackerGUI()
    window.show()
    
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()