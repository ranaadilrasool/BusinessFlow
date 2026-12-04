import streamlit as st
import pandas as pd
from database import get_connection
from datetime import date, datetime
import resend  
import auth 

# Ensure user is logged in
if not st.session_state.get("logged_in"):
    st.error("Please log in first.")
    st.stop()

auth.render_sidebar()

user_role = st.session_state.get("user_role")
user_id = st.session_state.get("user_id")

# ==========================================
# OWNER VIEW: Create, View, and Manage Tasks
# ==========================================
if user_role == "owner":
    st.title("✅ Task Management")
    st.write("Create tasks for your projects and track employee progress.")

    # Added a 3rd tab for managing
    tab1, tab2, tab3 = st.tabs(["➕ Create Task", "📋 All Tasks", "✏️ Manage / Delete"])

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
                        with get_connection() as conn:
                            cursor = conn.cursor()
                            cursor.execute("""
                                INSERT INTO tasks (project_id, title, description, assigned_employee_id, due_date, priority, status, progress_percentage)
                                VALUES (?, ?, ?, ?, ?, ?, 'Assigned', 0)
                            """, (proj_id, task_title, task_desc, emp_id, due_date, priority))
                            conn.commit()
                        
                        # Send Email Notification
                        try:
                            resend.api_key = st.secrets["RESEND_API_KEY"] 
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
                    "id": "ID", "title": "Task", "project": "Project", "assigned_to": "Employee",
                    "due_date": "Due Date", "priority": "Priority", "status": "Status",
                    "progress_percentage": st.column_config.ProgressColumn("Progress", format="%d%%", min_value=0, max_value=100)
                }
            )

    with tab3:
        st.subheader("Edit or Delete a Task")
        
        with get_connection() as conn:
            df_task_manage = pd.read_sql_query("SELECT * FROM tasks", conn)
            df_proj_manage = pd.read_sql_query("SELECT id, title FROM projects", conn)
            df_emp_manage = pd.read_sql_query("SELECT id, full_name FROM users WHERE role = 'employee'", conn)
        
        if df_task_manage.empty:
            st.info("No tasks to manage.")
        else:
            task_options = dict(zip(df_task_manage['id'], df_task_manage['title']))
            selected_task_id = st.selectbox("Select Task to Manage", options=list(task_options.keys()), format_func=lambda x: f"ID {x}: {task_options[x]}")
            
            task_data = df_task_manage[df_task_manage['id'] == selected_task_id].iloc[0]
            
            # Format dropdown dictionaries
            proj_opts = dict(zip(df_proj_manage['id'], df_proj_manage['title']))
            emp_opts = dict(zip(df_emp_manage['id'], df_emp_manage['full_name']))
            
            # Handle date conversion
            try:
                current_due_date = datetime.strptime(str(task_data['due_date']), '%Y-%m-%d').date()
            except:
                current_due_date = date.today()

            with st.form("edit_task_form"):
                st.write(f"Editing Task ID: **{task_data['id']}**")
                edit_title = st.text_input("Task Title", value=task_data['title'])
                edit_desc = st.text_area("Instructions", value=task_data['description'])
                
                col1, col2 = st.columns(2)
                with col1:
                    # Get index for selectbox
                    proj_index = list(proj_opts.keys()).index(task_data['project_id']) if task_data['project_id'] in proj_opts else 0
                    edit_proj = st.selectbox("Project", options=list(proj_opts.keys()), format_func=lambda x: proj_opts[x], index=proj_index)
                    
                    emp_index = list(emp_opts.keys()).index(task_data['assigned_employee_id']) if task_data['assigned_employee_id'] in emp_opts else 0
                    edit_emp = st.selectbox("Assigned To", options=list(emp_opts.keys()), format_func=lambda x: emp_opts[x], index=emp_index)
                with col2:
                    edit_due = st.date_input("Due Date", value=current_due_date)
                    edit_priority = st.selectbox("Priority", ["Low", "Medium", "High"], index=["Low", "Medium", "High"].index(task_data['priority']))
                
                edit_status = st.selectbox("Status", ["Assigned", "In Progress", "Blocked", "Completed"], index=["Assigned", "In Progress", "Blocked", "Completed"].index(task_data['status']) if task_data['status'] in ["Assigned", "In Progress", "Blocked", "Completed"] else 0)
                
                col3, col4 = st.columns(2)
                with col3:
                    update_task_btn = st.form_submit_button("Update Task", type="primary")
                with col4:
                    delete_task_btn = st.form_submit_button("Delete Task", type="secondary")
                    
                if update_task_btn:
                    with get_connection() as conn:
                        cursor = conn.cursor()
                        cursor.execute("""
                            UPDATE tasks 
                            SET title = ?, description = ?, project_id = ?, assigned_employee_id = ?, due_date = ?, priority = ?, status = ?
                            WHERE id = ?
                        """, (edit_title, edit_desc, edit_proj, edit_emp, edit_due, edit_priority, edit_status, selected_task_id))
                        conn.commit()
                    st.success("Task updated successfully!")
                    st.rerun()
                    
                if delete_task_btn:
                    with get_connection() as conn:
                        cursor = conn.cursor()
                        # Delete progress updates history first
                        cursor.execute("DELETE FROM progress_updates WHERE task_id = ?", (selected_task_id,))
                        # Then delete the task
                        cursor.execute("DELETE FROM tasks WHERE id = ?", (selected_task_id,))
                        conn.commit()
                    st.error("Task deleted successfully.")
                    st.rerun()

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
                            cursor.execute("UPDATE tasks SET status = ?, progress_percentage = ? WHERE id = ?", (new_status, new_progress, row['id']))
                            cursor.execute("""
                                INSERT INTO progress_updates (task_id, employee_id, status, progress_percentage, comment)
                                VALUES (?, ?, ?, ?, ?)
                            """, (row['id'], user_id, new_status, new_progress, comment))
                            conn.commit()
                        st.success("Task updated successfully!")
                        st.rerun()