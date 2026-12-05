import streamlit as st
import pandas as pd
import auth
from database import get_connection
from datetime import date

if not st.session_state.get("logged_in") or st.session_state.get("user_role") != "owner":
    st.error("Access Denied.")
    st.stop()

auth.render_sidebar()
owner_id = st.session_state.get("user_id")

st.title("📁 Project Management")
st.write("Create projects and assign them to your team.")

tab1, tab2, tab3 = st.tabs(["➕ Create Project", "📋 All Projects", "✏️ Manage / Delete"])

with tab1:
    st.subheader("Assign a New Project")
    with get_connection() as conn:
        df_emp = pd.read_sql_query("SELECT id, full_name FROM users WHERE role = 'employee' AND owner_id = ?", conn, params=(owner_id,))
    
    if df_emp.empty:
        st.warning("You need to add an employee first before you can assign a project.")
    else:
        employee_options = dict(zip(df_emp['id'], df_emp['full_name']))
        with st.form("create_project_form"):
            title = st.text_input("Project Title *")
            description = st.text_area("Project Description / Instructions *")
            
            col1, col2 = st.columns(2)
            with col1:
                assigned_emp_id = st.selectbox("Assign To", options=list(employee_options.keys()), format_func=lambda x: employee_options[x])
                start_date = st.date_input("Start Date", date.today())
            with col2:
                deadline = st.date_input("Deadline", date.today())
                priority = st.selectbox("Priority", ["Low", "Medium", "High"])
            
            status = st.selectbox("Initial Status", ["Planned", "Assigned", "In Progress"])
            submit_proj = st.form_submit_button("Create & Assign Project", type="primary")
            
            if submit_proj:
                if title and description:
                    with get_connection() as conn:
                        cursor = conn.cursor()
                        cursor.execute("""
                            INSERT INTO projects (title, description, assigned_employee_id, start_date, deadline, priority, status, owner_id)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """, (title, description, assigned_emp_id, start_date, deadline, priority, status, owner_id))
                        conn.commit()
                    st.success(f"Project '{title}' created successfully!")
                else:
                    st.warning("Title and Description are required.")

with tab2:
    st.subheader("All Projects")
    with get_connection() as conn:
        query = """
            SELECT p.id, p.title, u.full_name as assigned_to, p.priority, p.deadline, p.status 
            FROM projects p
            LEFT JOIN users u ON p.assigned_employee_id = u.id
            WHERE p.owner_id = ?
            ORDER BY p.id DESC
        """
        df_projects = pd.read_sql_query(query, conn, params=(owner_id,))
    
    if df_projects.empty:
        st.info("No projects created yet.")
    else:
        st.dataframe(
            df_projects, use_container_width=True, hide_index=True,
            column_config={"id": "ID", "title": "Project Title", "assigned_to": "Assigned To", "priority": "Priority", "deadline": "Deadline", "status": "Status"}
        )

with tab3:
    st.subheader("Edit or Delete a Project")
    with get_connection() as conn:
        df_proj_manage = pd.read_sql_query("SELECT id, title, description, priority, status FROM projects WHERE owner_id = ?", conn, params=(owner_id,))
    
    if df_proj_manage.empty:
        st.info("No projects to manage.")
    else:
        proj_options = dict(zip(df_proj_manage['id'], df_proj_manage['title']))
        selected_proj_id = st.selectbox("Select Project to Manage", options=list(proj_options.keys()), format_func=lambda x: proj_options[x])
        
        proj_data = df_proj_manage[df_proj_manage['id'] == selected_proj_id].iloc[0]
        
        with st.form("edit_project_form"):
            st.write(f"Editing Project ID: **{proj_data['id']}**")
            new_title = st.text_input("Project Title", value=proj_data['title'])
            new_desc = st.text_area("Description", value=proj_data['description'])
            
            col1, col2 = st.columns(2)
            with col1:
                new_priority = st.selectbox("Priority", ["Low", "Medium", "High"], index=["Low", "Medium", "High"].index(proj_data['priority']))
            with col2:
                new_status = st.selectbox("Status", ["Planned", "Assigned", "In Progress", "Completed"], index=["Planned", "Assigned", "In Progress", "Completed"].index(proj_data['status']) if proj_data['status'] in ["Planned", "Assigned", "In Progress", "Completed"] else 0)
            
            col3, col4 = st.columns(2)
            with col3:
                update_btn = st.form_submit_button("Update Project", type="primary")
            with col4:
                delete_btn = st.form_submit_button("Delete Project", type="secondary")
                
            if update_btn:
                with get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("UPDATE projects SET title = ?, description = ?, priority = ?, status = ? WHERE id = ?", (new_title, new_desc, new_priority, new_status, selected_proj_id))
                    conn.commit()
                st.success("Project updated successfully!")
                st.rerun()
                
            if delete_btn:
                with get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM progress_updates WHERE task_id IN (SELECT id FROM tasks WHERE project_id = ?)", (selected_proj_id,))
                    cursor.execute("DELETE FROM tasks WHERE project_id = ?", (selected_proj_id,))
                    cursor.execute("DELETE FROM projects WHERE id = ?", (selected_proj_id,))
                    conn.commit()
                st.error(f"Project and its tasks deleted.")
                st.rerun()