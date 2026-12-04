import streamlit as st
import pandas as pd
import auth
from database import get_connection

if not st.session_state.get("logged_in") or st.session_state.get("user_role") != "owner":
    st.error("Access Denied. You must be an Owner to view this page.")
    st.stop()

auth.render_sidebar()

st.title("👥 Employee Management")
st.write("Add new employees and manage your team.")

# 3 tabs
tab1, tab2, tab3 = st.tabs(["➕ Add Employee", "📋 Employee Directory", "✏️ Manage / Delete"])

with tab1:
    st.subheader("Create a New Employee Account")
    st.info("The employee will use this email and password to log in to their portal.")
    with st.form("add_employee_form"):
        col1, col2 = st.columns(2)
        with col1:
            full_name = st.text_input("Full Name *")
            email = st.text_input("Email Address *")
        with col2:
            password = st.text_input("Initial Password *", type="password")
            department = st.selectbox("Department", ["Engineering", "Design", "Marketing", "Sales", "Management"])
        
        submit_emp = st.form_submit_button("Create Employee", type="primary")
        if submit_emp:
            if full_name and email and password:
                success, msg = auth.create_user(full_name, email, password, role="employee", department=department)
                if success:
                    st.success(f"Employee {full_name} created successfully!")
                else:
                    st.error(msg)
            else:
                st.warning("Please fill in all required fields (*).")

with tab2:
    st.subheader("Current Employees")
    with get_connection() as conn:
        df_employees = pd.read_sql_query("SELECT id, full_name, email, department, role FROM users WHERE role = 'employee'", conn)
    
    if df_employees.empty:
        st.info("No employees added yet.")
    else:
        st.dataframe(
            df_employees, use_container_width=True, hide_index=True,
            column_config={"id": "ID", "full_name": "Name", "email": "Email", "department": "Department", "role": "Role"}
        )

with tab3:
    st.subheader("Edit or Delete an Employee")
    with get_connection() as conn:
        df_emp_manage = pd.read_sql_query("SELECT id, full_name, email, department FROM users WHERE role = 'employee'", conn)
    
    if df_emp_manage.empty:
        st.info("No employees to manage.")
    else:
        emp_options = dict(zip(df_emp_manage['id'], df_emp_manage['full_name']))
        selected_emp_id = st.selectbox("Select Employee to Manage", options=list(emp_options.keys()), format_func=lambda x: emp_options[x])
        
        emp_data = df_emp_manage[df_emp_manage['id'] == selected_emp_id].iloc[0]
        
        with st.form("edit_employee_form"):
            st.write(f"Editing: **{emp_data['full_name']}**")
            
            # Added Email field here
            new_name = st.text_input("Full Name", value=emp_data['full_name'])
            new_email = st.text_input("Email Address", value=emp_data['email'])
            new_dept = st.selectbox("Department", ["Engineering", "Design", "Marketing", "Sales", "Management"], index=["Engineering", "Design", "Marketing", "Sales", "Management"].index(emp_data['department']))
            
            st.divider()
            
            # Added Password reset field here
            new_password = st.text_input("New Password (leave blank to keep current)", type="password")
            
            col1, col2 = st.columns(2)
            with col1:
                update_btn = st.form_submit_button("Update Employee", type="primary")
            with col2:
                delete_btn = st.form_submit_button("Delete Employee", type="secondary")
                
            if update_btn:
                with get_connection() as conn:
                    cursor = conn.cursor()
                    
                    if new_password:
                        # If they typed a new password, hash it and update everything
                        hashed_pw = auth.hash_password(new_password)
                        cursor.execute("""
                            UPDATE users 
                            SET full_name = ?, email = ?, department = ?, password_hash = ? 
                            WHERE id = ?
                        """, (new_name, new_email, new_dept, hashed_pw, selected_emp_id))
                    else:
                        # If password is blank, update everything EXCEPT the password
                        cursor.execute("""
                            UPDATE users 
                            SET full_name = ?, email = ?, department = ? 
                            WHERE id = ?
                        """, (new_name, new_email, new_dept, selected_emp_id))
                        
                    conn.commit()
                st.success("Employee updated successfully!")
                st.rerun()
                
            if delete_btn:
                with get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM progress_updates WHERE employee_id = ?", (selected_emp_id,))
                    cursor.execute("DELETE FROM tasks WHERE assigned_employee_id = ?", (selected_emp_id,))
                    cursor.execute("DELETE FROM projects WHERE assigned_employee_id = ?", (selected_emp_id,))
                    cursor.execute("DELETE FROM users WHERE id = ?", (selected_emp_id,))
                    conn.commit()
                st.error(f"Employee and all their assigned data deleted.")
                st.rerun()