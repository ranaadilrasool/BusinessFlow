import sqlite3
import os

def get_connection():
    os.makedirs("data", exist_ok=True)
    return sqlite3.connect("data/businessflow.db")

def initialize_db():
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Create Users Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT CHECK(role IN ('owner', 'employee')),
                department TEXT,
                owner_id INTEGER
            )
        """)
        
        # Create Projects Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                assigned_employee_id INTEGER,
                start_date TEXT,
                deadline TEXT,
                priority TEXT,
                status TEXT,
                owner_id INTEGER
            )
        """)
        
        # Create Tasks Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER,
                title TEXT NOT NULL,
                description TEXT,
                assigned_employee_id INTEGER,
                due_date TEXT,
                priority TEXT,
                status TEXT,
                progress_percentage INTEGER DEFAULT 0
            )
        """)
        
        # Create Progress Updates Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS progress_updates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER,
                employee_id INTEGER,
                status TEXT,
                progress_percentage INTEGER,
                comment TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)