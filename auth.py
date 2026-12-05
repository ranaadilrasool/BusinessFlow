import bcrypt
import streamlit as st
from database import get_connection

# --- PASSWORD SECURITY ---
def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')

def verify_password(password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))

# --- USER DATABASE OPERATIONS ---
def check_if_owner_exists() -> bool:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'owner'")
        count = cursor.fetchone()[0]
        return count > 0

def create_user(full_name, email, password, role, department="General", owner_id=None):
    hashed_pw = hash_password(password)
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO users (full_name, email, password_hash, role, department, owner_id)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (full_name, email, hashed_pw, role, department, owner_id))
            conn.commit()
            return True, "User created successfully."
    except Exception as e:
        return False, f"Error: {str(e)}"

def authenticate_user(email, password):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, full_name, password_hash, role FROM users WHERE email = ?", (email,))
        user = cursor.fetchone()
        
        if user:
            if verify_password(password, user[2]):
                return {"id": user[0], "full_name": user[1], "role": user[3]}
    return None

def change_user_password(user_id, new_password):
    hashed_pw = hash_password(new_password)
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hashed_pw, user_id))
            conn.commit()
            return True, "Password updated successfully!"
    except Exception as e:
        return False, f"Error: {str(e)}"

# --- SIDEBAR UI ---
def render_sidebar():
    with st.sidebar:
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
        
        with st.expander("🔑 Change Password"):
            with st.form("change_pw_form"):
                new_pw = st.text_input("New Password", type="password")
                if st.form_submit_button("Update Password"):
                    if new_pw:
                        success, msg = change_user_password(st.session_state.get('user_id'), new_pw)
                        if success:
                            st.success(msg)
                        else:
                            st.error(msg)
                    else:
                        st.warning("Password cannot be empty.")

        if st.button("Log Out", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.user_name = ""
            st.session_state.user_role = ""
            st.rerun()