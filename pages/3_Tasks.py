import streamlit as st
import pandas as pd
from database import get_connection
from datetime import date
import resend  
import auth  # <-- ADDED THIS

# Ensure user is logged in
if not st.session_state.get("logged_in"):
    st.error("Please log in first.")
    st.stop()

# Add the custom sidebar
auth.render_sidebar()  # <-- ADDED THIS

user_role = st.session_state.get("user_role")
user_id = st.session_state.get("user_id")

# ==========================================
# OWNER VIEW: Create and View All Tasks
# ==========================================
if user_role == "owner":
    st.title("✅ Task Management")
    st.write("Create tasks for your projects and track employee progress.")

    tab1, tab2 = st.tabs(["➕ Create Task", "📋 All Tasks"])

    with tab1:
        st.subheader("Assign a New Task")
        
        with get_connection() as conn:
            df_projects = pd.read_sql_query("SELECT id, title FROM projects", conn)
            df_employees = pd.read_sql_query("SELECT id, full_name, email FROM users WHERE role = 'employee'", conn)
        
        if df_projects.empty or df_employees.empty:
            st.warning("You need at least one project and one employee before creating a task.")
        else:
            project_options = dict(zip(df_projects['id'], df_projects['title']))
            employee_options = dict(zip(df_employees['id'], df_employees['full_name']))

            with st.form("create_task_form"):
                task_title = st.text_input("Task Title *")
                task_desc = st.text_area("Task Instructions *")
                
                col1, col2 = st.columns(2)
                with col1:
                    proj_id = st.selectbox("Link to Project", options=list(project_options.keys()), format_func=lambda x: project_options[x])
                    emp_id = st.selectbox("Assign To", options=list(employee_options.keys()), format_func=lambda x: employee_options[x])
                with col2:
                    due_date = st.date_input("Due Date", date.today())
                    priority = st.selectbox("Priority", ["Low", "Medium", "High"])
                
                submit_task = st.form_submit_button("Create Task", type="primary")
                
                if submit_task:
                    if task_title and task_desc:
                        # 1. Save the task to the database
                        with get_connection() as conn:
                            cursor = conn.cursor()
                            cursor.execute("""
                                INSERT INTO tasks (project_id, title, description, assigned_employee_id, due_date, priority, status, progress_percentage)
                                VALUES (?, ?, ?, ?, ?, ?, 'Assigned', 0)
                            """, (proj_id, task_title, task_desc, emp_id, due_date, priority))
                            conn.commit()
                        
                        # 2. Send the Email Notification via Resend
                        try:
                            # PASTE YOUR NEW API KEY HERE
                            resend.api_key = "PASTE_YOUR_NEW_KEY_HERE" 
                            
                            emp_email = df_employees.loc[df_employees['id'] == emp_id, 'email'].values[0]
                            
                            params = {
                                "from": "onboarding@resend.dev",
                                "to": [emp_email],
                                "subject": f"New Task Assigned: {task_title}",
                                "html": f"""
                                    <h3>Hi, you have a new task assigned to you!</h3>
                                    <p><strong>Task:</strong> {task_title}</p>
                                    <p><strong>Project:</strong> {project_options[proj_id]}</p>
                                    <p><strong>Due Date:</strong> {due_date}</p>
                                    <p><strong>Priority:</strong> {priority}</p>
                                    <br>
                                    <p>Log in to BusinessFlow to see more details and update your progress.</p>
                                """
                            }
                            resend.Emails.send(params)
                            st.toast("📧 Notification email sent successfully!")
                            
                        except Exception as e:
                            st.warning(f"Task saved, but email failed to send: {e}")

                        st.success(f"Task '{task_title}' created and assigned successfully!")
                    else:
                        st.warning("Please fill in the title and instructions.")

    with tab2:
        st.subheader("All Tasks Overview")
        
        with get_connection() as conn:
            query = """
                SELECT t.id, t.title, p.title as project, u.full_name as assigned_to, t.due_date, t.priority, t.status, t.progress_percentage 
                FROM tasks t
                JOIN projects p ON t.project_id = p.id
                LEFT JOIN users u ON t.assigned_employee_id = u.id
                ORDER BY t.id DESC
            """
            df_tasks = pd.read_sql_query(query, conn)
        
        if df_tasks.empty:
            st.info("No tasks created yet.")
        else:
            st.dataframe(
                df_tasks, 
                use_container_width=True, 
                hide_index=True,
                column_config={
                    "id": "ID",
                    "title": "Task",
                    "project": "Project",
                    "assigned_to": "Employee",
                    "due_date": "Due Date",
                    "priority": "Priority",
                    "status": "Status",
                    "progress_percentage": st.column_config.ProgressColumn(
                        "Progress", format="%d%%", min_value=0, max_value=100
                    )
                }
            )

# ==========================================
# EMPLOYEE VIEW: Update Own Tasks
# ==========================================
else:
    st.title("✅ My Tasks")
    st.write("Here are your assigned tasks. Update your progress below.")

    with get_connection() as conn:
        query = """
            SELECT t.id, t.title, t.description, p.title as project, t.due_date, t.priority, t.status, t.progress_percentage
            FROM tasks t
            JOIN projects p ON t.project_id = p.id
            WHERE t.assigned_employee_id = ?
            ORDER BY t.due_date ASC
        """
        df_my_tasks = pd.read_sql_query(query, conn, params=(user_id,))
    
    if df_my_tasks.empty:
        st.info("You currently have no tasks assigned.")
    else:
        for index, row in df_my_tasks.iterrows():
            status_color = "#8B5CF6" 
            if row['status'] == "Completed": status_color = "#10B981" 
            if row['status'] == "Blocked": status_color = "#EF4444" 

            with st.expander(f"📌 {row['title']} ({row['project']})"):
                st.write(f"**Instructions:** {row['description']}")
                st.write(f"**Due Date:** {row['due_date']} | **Priority:** {row['priority']}")
                st.markdown(f"**Current Status:** <span style='color:{status_color}; font-weight:bold;'>{row['status']}</span>", unsafe_allow_html=True)
                
                st.progress(row['progress_percentage'] / 100, text=f"{row['progress_percentage']}% Complete")
                st.divider()
                
                with st.form(f"update_task_{row['id']}"):
                    st.write("**Update Progress**")
                    col1, col2 = st.columns(2)
                    with col1:
                        new_status = st.selectbox("Status", ["Assigned", "In Progress", "Blocked", "Completed"], index=["Assigned", "In Progress", "Blocked", "Completed"].index(row['status']))
                    with col2:
                        new_progress = st.slider("Progress %", 0, 100, int(row['progress_percentage']))
                    
                    comment = st.text_area("Add a comment (What did you do? Any problems?)")
                    
                    if st.form_submit_button("Save Update", type="primary"):
                        if new_status == "Completed":
                            new_progress = 100
                            
                        with get_connection() as conn:
                            cursor = conn.cursor()
                            cursor.execute("""
                                UPDATE tasks 
                                SET status = ?, progress_percentage = ? 
                                WHERE id = ?
                            """, (new_status, new_progress, row['id']))
                            
                            cursor.execute("""
                                INSERT INTO progress_updates (task_id, employee_id, status, progress_percentage, comment)
                                VALUES (?, ?, ?, ?, ?)
                            """, (row['id'], user_id, new_status, new_progress, comment))
                            
                            conn.commit()
                        st.success("Task updated successfully!")
                        st.rerun() 