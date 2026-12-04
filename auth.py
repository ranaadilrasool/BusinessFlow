import bcrypt
import streamlit as st
from database import get_connection

# --- PASSWORD SECURITY ---
def hash_password(password: str) -> str:
    """Converts a plain text password into a secure bcrypt hash."""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')

def verify_password(password: str, hashed_password: str) -> bool:
    """Checks if the entered password matches the stored hash."""
    return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))

# --- USER DATABASE OPERATIONS ---
def check_if_owner_exists() -> bool:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'owner'")
        count = cursor.fetchone()[0]
        return count > 0

def create_user(full_name, email, password, role, department="General"):
    """Creates a new user in the database with a hashed password."""
    hashed_pw = hash_password(password)
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO users (full_name, email, password_hash, role, department)
                VALUES (?, ?, ?, ?, ?)
            """, (full_name, email, hashed_pw, role, department))
            conn.commit()
            return True, "User created successfully."
    except Exception as e:
        return False, f"Error: {str(e)}"

def authenticate_user(email, password):
    """Checks login credentials and returns the user data if correct."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, full_name, password_hash, role FROM users WHERE email = ?", (email,))
        user = cursor.fetchone()
        
        if user:
            # user[2] is the password_hash
            if verify_password(password, user[2]):
                return {
                    "id": user[0],
                    "full_name": user[1],
                    "role": user[3]
                }
    return None

# --- SIDEBAR UI ---
def render_sidebar():
    with st.sidebar:
        # Hides Streamlit's default ugly menu
        st.markdown("<style>[data-testid='stSidebarNav'] {display: none;}</style>", unsafe_allow_html=True)
        
        st.markdown("<h2 style='color: #6D28D9;'>💼 BusinessFlow</h2>", unsafe_allow_html=True)
        role = st.session_state.get("user_role", "")
        st.markdown(f"<p style='color: #64748B; font-size: 14px; margin-top: -15px;'>{role.capitalize()} Portal</p>", unsafe_allow_html=True)
        st.divider()
        
        if role == "owner":
            st.page_link("app.py", label="Dashboard", icon="🏠")
            st.page_link("pages/1_Employees.py", label="Employees", icon="👥")
            st.page_link("pages/2_Projects.py", label="Projects", icon="📁")
            st.page_link("pages/3_Tasks.py", label="Tasks", icon="✅")
            st.page_link("pages/4_Automation.py", label="Automation", icon="⚙️")
            st.page_link("pages/5_Reports.py", label="Reports", icon="📈")
        elif role == "employee":
            st.page_link("app.py", label="My Dashboard", icon="🏠")
            st.page_link("pages/3_Tasks.py", label="My Tasks", icon="✅")
        
        st.divider()
        st.write(f"👤 **{st.session_state.get('user_name', 'User')}**")
        if st.button("Log Out", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.user_name = ""
            st.session_state.user_role = ""
            st.rerun()