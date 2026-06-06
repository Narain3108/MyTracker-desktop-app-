use rusqlite::{params, Connection, Result};
use std::fs;
use std::path::Path;
use chrono::{DateTime, Utc};
use serde::Serialize;

#[derive(Debug, Serialize)]
pub struct AppLog {
    pub id: i64,
    pub app_name: String,
    pub window_title: String,
    pub start_time: String,
    pub end_time: String,
    pub duration_seconds: f64,
}

#[derive(Debug, Serialize)]
pub struct BatteryLog {
    pub id: i64,
    pub timestamp: String,
    pub level: i32,
    pub status: String,
}

pub struct Database {
    db_path: String,
}

impl Database {
    pub fn new(app_handle: &tauri::AppHandle) -> Self {
        let app_dir = app_handle.path().app_data_dir().expect("failed to get app data dir");
        fs::create_dir_all(&app_dir).expect("failed to create app data dir");
        let db_path = app_dir.join("tracker.db");
        
        let db = Database {
            db_path: db_path.to_string_lossy().into_owned(),
        };
        
        db.init().expect("failed to init db");
        db
    }

    fn connect(&self) -> Result<Connection> {
        Connection::open(&self.db_path)
    }

    pub fn init(&self) -> Result<()> {
        let conn = self.connect()?;
        
        conn.execute(
            "CREATE TABLE IF NOT EXISTS app_logs (
                id INTEGER PRIMARY KEY,
                app_name TEXT NOT NULL,
                window_title TEXT,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                duration_seconds REAL NOT NULL
            )",
            [],
        )?;

        conn.execute(
            "CREATE TABLE IF NOT EXISTS battery_logs (
                id INTEGER PRIMARY KEY,
                timestamp TEXT NOT NULL,
                level INTEGER NOT NULL,
                status TEXT NOT NULL
            )",
            [],
        )?;
        
        Ok(())
    }

    pub fn insert_app_log(&self, app_name: &str, window_title: &str, start: DateTime<Utc>, end: DateTime<Utc>) -> Result<()> {
        let conn = self.connect()?;
        let duration = (end - start).num_milliseconds() as f64 / 1000.0;
        
        conn.execute(
            "INSERT INTO app_logs (app_name, window_title, start_time, end_time, duration_seconds)
             VALUES (?1, ?2, ?3, ?4, ?5)",
            params![app_name, window_title, start.to_rfc3339(), end.to_rfc3339(), duration],
        )?;
        Ok(())
    }

    pub fn insert_battery_log(&self, level: i32, status: &str) -> Result<()> {
        let conn = self.connect()?;
        conn.execute(
            "INSERT INTO battery_logs (timestamp, level, status)
             VALUES (?1, ?2, ?3)",
            params![Utc::now().to_rfc3339(), level, status],
        )?;
        Ok(())
    }

    pub fn get_today_usage(&self) -> Result<Vec<(String, f64)>> {
        let conn = self.connect()?;
        // Get start of day
        let today = Utc::now().date_naive().and_hms_opt(0, 0, 0).unwrap().to_string();
        
        let mut stmt = conn.prepare(
            "SELECT app_name, SUM(duration_seconds) 
             FROM app_logs 
             WHERE start_time >= ?1 
             GROUP BY app_name 
             ORDER BY SUM(duration_seconds) DESC"
        )?;
        
        let rows = stmt.query_map(params![today], |row| {
            Ok((row.get(0)?, row.get(1)?))
        })?;

        let mut result = Vec::new();
        for row in rows {
            result.push(row?);
        }
        Ok(result)
    }

    pub fn get_battery_history(&self) -> Result<Vec<BatteryLog>> {
        let conn = self.connect()?;
        let today = Utc::now().date_naive().and_hms_opt(0, 0, 0).unwrap().to_string();

        let mut stmt = conn.prepare(
            "SELECT id, timestamp, level, status 
             FROM battery_logs 
             WHERE timestamp >= ?1 
             ORDER BY timestamp ASC"
        )?;
        
        let rows = stmt.query_map(params![today], |row| {
            Ok(BatteryLog {
                id: row.get(0)?,
                timestamp: row.get(1)?,
                level: row.get(2)?,
                status: row.get(3)?,
            })
        })?;

        let mut result = Vec::new();
        for row in rows {
            result.push(row?);
        }
        Ok(result)
    }
}
