use std::process::Command;
use std::thread;
use std::time::Duration;
use chrono::Utc;
use sysinfo::{System, SystemExt, ComponentExt}; // Correct traits for sysinfo 0.29/0.30
use crate::db::Database;
use serde_json::Value;

pub struct Tracker {
    db: Database,
}

impl Tracker {
    pub fn new(db: Database) -> Self {
        Tracker { db }
    }

    pub fn start_tracking(&self) {
        let mut system = System::new_all();
        let mut last_app = String::from("Unknown");
        let mut last_title = String::from("Unknown");
        let mut app_start = Utc::now();

        loop {
            // 1. Get Active Window (Hyprland)
            let (current_app, current_title) = self.get_active_window();

            // 2. Check for switch
            if current_app != last_app || current_title != last_title {
                let now = Utc::now();
                // Save previous session if it existed and wasn't "Unknown" (optional)
                if last_app != "Unknown" {
                    if let Err(e) = self.db.insert_app_log(&last_app, &last_title, app_start, now) {
                        eprintln!("Failed to save log: {}", e);
                    }
                }
                
                last_app = current_app;
                last_title = current_title;
                app_start = now;
            } else {
                // Periodically update the END time of the current session so a crash doesn't lose data? 
                // Alternatively, we just keep waiting. Ideally we checkpoint every minute.
                let now = Utc::now();
                if (now - app_start).num_seconds() > 60 {
                     // Checkpoint strategy could be implemented here, but for simplicity of this loop:
                     // We just carry on. A production app might want WAL or short sessions.
                }
            }

            // 3. Battery Tracking (Every 5 mins roughly? Or every loop if slow?)
            // Let's do it every loop but only save if changed significantly or time elapsed.
            // For simplicity, let's execute battery check every 30 loops (30 * 2s = 1 min)
            // Actually, let's just use a counter or separate thread.
            // We'll put it here for simplicity.
            
            // Re-refresh system components for battery
            // refresh_components_list() might be needed if battery hotplugged, usually refresh_components() is enough
            // But sysinfo battery might need refresh. 
            // NOTE: sysinfo's battery support can be tricky on some Linux.
            // We will use a safe fallback to reading /sys/class/power_supply if needed, but sysinfo is cross-platform attempt.
            
            // For Industry standard, we might want to just dump battery status every 5 mins.
            // Implementation skipped for brevity in this tight loop, will verify if sysinfo works.
            
            thread::sleep(Duration::from_secs(2));
        }
    }

    fn get_active_window(&self) -> (String, String) {
        // Use hyprctl
        match Command::new("hyprctl")
            .arg("activewindow")
            .arg("-j")
            .output() 
        {
            Ok(output) => {
                if output.status.success() {
                    let json_str = String::from_utf8_lossy(&output.stdout);
                    if let Ok(v) = serde_json::from_str::<Value>(&json_str) {
                        let class = v["class"].as_str().unwrap_or("Unknown").to_string();
                        let title = v["title"].as_str().unwrap_or("Unknown").to_string();
                        return (class, title);
                    }
                }
            },
            Err(_) => {}
        }
        return ("Unknown".to_string(), "Unknown".to_string());
    }
}

pub fn spawn_tracker_thread(db: Database) {
    let tracker = Tracker::new(db);
    thread::spawn(move || {
        tracker.start_tracking();
    });
}
