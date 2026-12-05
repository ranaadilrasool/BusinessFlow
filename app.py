import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import auth 
import os
from database import get_connection, initialize_db

# 1. Set up the page
st.set_page_config(page_title="BusinessFlow", page_icon="💼", layout="wide")

# Ensure the data directory exists on the cloud server
if not os.path.exists("data"):
    os.makedirs("data")

# Build the database tables on startup
initialize_db()

# Initialize session state
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "user_name" not in st.session_state:
    st.session_state.user_name = ""
if "user_role" not in st.session_state:
    st.session_state.user_role = ""

# Custom CSS
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
    .stApp { background-color: #F8F9FC; }
    [data-testid="stSidebar"] { background-color: #FFFFFF; border-right: 1px solid #E2E8F0; }
    #MainMenu {visibility: hidden;} footer {visibility: hidden;}
    [data-testid="stSidebarNav"] { display: none; }
    .kpi-card { background-color: #FFFFFF; border-radius: 16px; padding: 20px; box-shadow: 0 4px 12px rgba(0,0,0,0.03); border: 1px solid #F1F5F9; display: flex; align-items: center; gap: 15px; }
    .kpi-icon { width: 48px; height: 48px; border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 24px; }
    .kpi-info p { margin: 0; color: #64748B; font-size: 14px; font-weight: 500; }
    .kpi-info h3 { margin: 0; color: #1E293B; font-size: 24px; font-weight: 700; }
    .login-box { background-color: #FFFFFF; padding: 40px; border-radius: 16px; box-shadow: 0 10px 25px rgba(0,0,0,0.05); max-width: 450px; margin: 0 auto; }
</style>
""", unsafe_allow_html=True)


# ==========================================
# LOGIN / SIGNUP SCREEN
# ==========================================
if not st.session_state.logged_in:
    st.write("<br><br>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown('<div class="login-box">', unsafe_allow_html=True)
        st.markdown("<h2 style='text-align: center; color: #6D28D9;'>💼 BusinessFlow</h2>", unsafe_allow_html=True)
        
        # 3 Tabs: Owner Login, Employee Login, Sign Up
        tab1, tab2, tab3 = st.tabs(["👑 Owner Login", "👤 Employee Login", "📝 Create Account"])

        # --- OWNER LOGIN ---
        with tab1:
            with st.form("owner_login_form"):
                email = st.text_input("Email Address", key="owner_email")
                password = st.text_input("Password", type="password", key="owner_pw")
                submit_login = st.form_submit_button("Log In as Owner", type="primary", use_container_width=True)
                
                if submit_login:
                    user = auth.authenticate_user(email, password)
                    if user:
                        if user["role"] == "owner":
                            st.session_state.logged_in = True
                            st.session_state.user_name = user["full_name"]
                            st.session_state.user_role = user["role"]
                            st.session_state.user_id = user["id"]
                            st.rerun()
                        else:
                            st.error("Access Denied: This is an Employee account. Please use the Employee Login tab.")
                    else:
                        st.error("Invalid email or password.")
        
        # --- EMPLOYEE LOGIN ---
        with tab2:
            with st.form("employee_login_form"):
                email_emp = st.text_input("Email Address", key="emp_email")
                password_emp = st.text_input("Password", type="password", key="emp_pw")
                submit_login_emp = st.form_submit_button("Log In as Employee", type="primary", use_container_width=True)
                
                if submit_login_emp:
                    user = auth.authenticate_user(email_emp, password_emp)
                    if user:
                        if user["role"] == "employee":
                            st.session_state.logged_in = True
                            st.session_state.user_name = user["full_name"]
                            st.session_state.user_role = user["role"]
                            st.session_state.user_id = user["id"]
                            st.rerun()
                        else:
                            st.error("Access Denied: This is an Owner account. Please use the Owner Login tab.")
                    else:
                        st.error("Invalid email or password.")
                        
        # --- SIGN UP (CREATE OWNER) ---
        with tab3:
            st.info("Create a new Owner account to start a new workspace.")
            with st.form("signup_form"):
                new_name = st.text_input("Full Name")
                new_email = st.text_input("Email Address")
                new_password = st.text_input("Password", type="password")
                submit_signup = st.form_submit_button("Create Owner Account", type="primary", use_container_width=True)
                
                if submit_signup:
                    if new_name and new_email and new_password:
                        success, msg = auth.create_user(new_name, new_email, new_password, role="owner", department="Management", owner_id=None)
                        if success:
                            st.success("Account created! Please log in using the Owner Login tab.")
                        else:
                            st.error(msg)
                    else:
                        st.warning("Please fill in all fields.")
                        
        st.markdown('</div>', unsafe_allow_html=True)


# ==========================================
# LOGGED IN VIEW
# ==========================================
else:
    auth.render_sidebar()
    owner_id = st.session_state.get("user_id")

    # ==========================================
    # OWNER DASHBOARD
    # ==========================================
    if st.session_state.user_role == "owner":
        col_header1, col_header2 = st.columns([3, 1])
        with col_header1:
            first_name = st.session_state.user_name.split()[0]
            st.markdown(f"<h2 style='margin-bottom: 0;'>Good morning, {first_name}! 👋</h2>", unsafe_allow_html=True)
            st.markdown("<p style='color: #64748B;'>Here's what's happening with your business today.</p>", unsafe_allow_html=True)
        with col_header2:
            search_query = st.text_input("Search", label_visibility="collapsed", placeholder="🔍 Search anything...")

        st.write("")

        # ==========================================
        # SEARCH RESULTS LOGIC (Filtered by Owner)
        # ==========================================
        if search_query:
            st.markdown(f"### 🔍 Search Results for '{search_query}'")
            with get_connection() as conn:
                # Only search employees for THIS owner
                df_s_emp = pd.read_sql_query(
                    "SELECT full_name, email, department, role FROM users WHERE (full_name LIKE ? OR email LIKE ?) AND owner_id = ?", 
                    conn, params=(f'%{search_query}%', f'%{search_query}%', owner_id)
                )
                # Only search projects for THIS owner
                df_s_proj = pd.read_sql_query(
                    "SELECT title, status, priority FROM projects WHERE title LIKE ? AND owner_id = ?", 
                    conn, params=(f'%{search_query}%', owner_id)
                )
                # Only search tasks for THIS owner's projects
                df_s_task = pd.read_sql_query(
                    "SELECT title, status, priority FROM tasks WHERE title LIKE ? AND project_id IN (SELECT id FROM projects WHERE owner_id = ?)", 
                    conn, params=(f'%{search_query}%', owner_id)
                )

            if df_s_emp.empty and df_s_proj.empty and df_s_task.empty:
                st.warning("No results found. Try a different keyword.")
            else:
                if not df_s_emp.empty:
                    st.write("**👥 Employees Found:**")
                    st.dataframe(df_s_emp, use_container_width=True, hide_index=True)
                if not df_s_proj.empty:
                    st.write("**📁 Projects Found:**")
                    st.dataframe(df_s_proj, use_container_width=True, hide_index=True)
                if not df_s_task.empty:
                    st.write("**✅ Tasks Found:**")
                    st.dataframe(df_s_task, use_container_width=True, hide_index=True)

        # ==========================================
        # NORMAL DASHBOARD (Hides if searching)
        # ==========================================
        else:
            with get_connection() as conn:
                cursor = conn.cursor()
                
                # ONLY COUNT PROJECTS AND EMPLOYEES FOR THIS OWNER
                cursor.execute("SELECT COUNT(*) FROM projects WHERE owner_id = ?", (owner_id,))
                real_projects = cursor.fetchone()[0]

                cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'employee' AND owner_id = ?", (owner_id,))
                real_employees = cursor.fetchone()[0]

                cursor.execute("SELECT COUNT(*) FROM tasks WHERE status = 'Pending'")
                real_pending = cursor.fetchone()[0]

                real_overdue = 0 

            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.markdown(f"""<div class="kpi-card"><div class="kpi-icon" style="background-color: #EDE9FE; color: #8B5CF6;">💼</div><div class="kpi-info"><p>Active Projects</p><h3>{real_projects}</h3></div></div>""", unsafe_allow_html=True)
            with col2:
                st.markdown(f"""<div class="kpi-card"><div class="kpi-icon" style="background-color: #FCE7F3; color: #EC4899;">👥</div><div class="kpi-info"><p>Total Employees</p><h3>{real_employees}</h3></div></div>""", unsafe_allow_html=True)
            with col3:
                st.markdown(f"""<div class="kpi-card"><div class="kpi-icon" style="background-color: #FEF3C7; color: #F59E0B;">✅</div><div class="kpi-info"><p>Pending Tasks</p><h3>{real_pending}</h3></div></div>""", unsafe_allow_html=True)
            with col4:
                st.markdown(f"""<div class="kpi-card"><div class="kpi-icon" style="background-color: #FEE2E2; color: #EF4444;">⚠️</div><div class="kpi-info"><p>Overdue Tasks</p><h3>{real_overdue}</h3></div></div>""", unsafe_allow_html=True)

            st.write("")
            st.markdown("### Recent Activity")
            st.info("To see detailed charts and analytics, click on 'Reports' in the sidebar.")

    # ==========================================
    # EMPLOYEE DASHBOARD
    # ==========================================
    else:
        first_name = st.session_state.user_name.split()[0]
        st.markdown(f"<h2 style='margin-bottom: 0;'>Welcome to your workspace, {first_name}! 🚀</h2>", unsafe_allow_html=True)
        st.markdown("<p style='color: #64748B;'>Here are the projects currently assigned to you.</p>", unsafe_allow_html=True)
        
        st.write("")
        
        with get_connection() as conn:
            query = """
                SELECT title, description, priority, deadline, status 
                FROM projects 
                WHERE assigned_employee_id = ?
            """
            df_my_projects = pd.read_sql_query(query, conn, params=(st.session_state.user_id,))
        
        if df_my_projects.empty:
            st.info("You have no projects assigned yet. Check back later!")
        else:
            for index, row in df_my_projects.iterrows():
                st.markdown(f"""
                <div style="background-color: #FFFFFF; border-radius: 16px; padding: 20px; box-shadow: 0 4px 12px rgba(0,0,0,0.03); border: 1px solid #F1F5F9; margin-bottom: 15px;">
                    <h4 style="margin-top:0; color:#1E293B;">📁 {row['title']}</h4>
                    <p style="color:#64748B; font-size:14px;">{row['description']}</p>
                    <div style="display:flex; gap: 20px; font-size:14px; font-weight:500;">
                        <span style="color: #EF4444;">🔥 Priority: {row['priority']}</span>
                        <span style="color: #F59E0B;">📅 Deadline: {row['deadline']}</span>
                        <span style="color: #8B5CF6;">⚡ Status: {row['status']}</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)