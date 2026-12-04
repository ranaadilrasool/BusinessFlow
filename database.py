import sqlite3
import os

# Define where the database file will live
DB_PATH = os.path.join("data", "businessflow.db")

def get_connection():
    """
    Creates a connection to the SQLite database.
    Enables foreign keys so relationships between tables work correctly.
    """
    # Make sure the 'data' folder exists before trying to create the database
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    # This is crucial: SQLite has foreign keys turned OFF by default
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def initialize_db():
    """
    Creates all the necessary tables if they don't already exist.
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # 1. USERS TABLE
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('owner', 'employee')),
                department TEXT,
                status TEXT DEFAULT 'Active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # 2. CLIENTS TABLE
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS clients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                company TEXT,
                email TEXT,
                phone TEXT,
                notes TEXT
            )
        """)
        
        # 3. PROJECTS TABLE
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                client_id INTEGER,
                assigned_employee_id INTEGER,
                start_date DATE,
                deadline DATE,
                priority TEXT CHECK(priority IN ('Low', 'Medium', 'High')),
                status TEXT CHECK(status IN ('Planned', 'Assigned', 'In Progress', 'On Hold', 'Completed', 'Cancelled')),
                FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE SET NULL,
                FOREIGN KEY (assigned_employee_id) REFERENCES users(id) ON DELETE SET NULL
            )
        """)
        
        # 4. TASKS TABLE
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                assigned_employee_id INTEGER,
                due_date DATE,
                priority TEXT CHECK(priority IN ('Low', 'Medium', 'High')),
                status TEXT CHECK(status IN ('Assigned', 'In Progress', 'Blocked', 'Completed')),
                progress_percentage INTEGER DEFAULT 0 CHECK(progress_percentage BETWEEN 0 AND 100),
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
                FOREIGN KEY (assigned_employee_id) REFERENCES users(id) ON DELETE SET NULL
            )
        """)
        
        # 5. PROGRESS UPDATES TABLE
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS progress_updates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER NOT NULL,
                employee_id INTEGER NOT NULL,
                status TEXT NOT NULL,
                progress_percentage INTEGER NOT NULL,
                comment TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE,
                FOREIGN KEY (employee_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        
        # 6. EMAIL LOGS TABLE
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS email_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                recipient_email TEXT NOT NULL,
                subject TEXT NOT NULL,
                status TEXT CHECK(status IN ('Sent', 'Failed', 'Skipped')),
                error_message TEXT,
                sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        print("Database initialized successfully!")

if __name__ == "__main__":
    initialize_db()