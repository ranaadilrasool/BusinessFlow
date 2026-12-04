import streamlit as st
import pandas as pd
import plotly.express as px
import auth
from database import get_connection

# Ensure user is logged in and is an Owner
if not st.session_state.get("logged_in") or st.session_state.get("user_role") != "owner":
    st.error("Access Denied. You must be an Owner to view this page.")
    st.stop()

# Add the custom sidebar
auth.render_sidebar()

st.title("📈 Reports & Analytics")
st.write("A real-time overview of your team's performance and project health.")
st.divider()

# Fetch data from the database
with get_connection() as conn:
    # 1. Get task status counts
    df_status = pd.read_sql_query("SELECT status, COUNT(*) as count FROM tasks GROUP BY status", conn)
    
    # 2. Get tasks per employee
    df_employee_tasks = pd.read_sql_query("""
        SELECT u.full_name as Employee, COUNT(t.id) as Tasks 
        FROM users u 
        LEFT JOIN tasks t ON u.id = t.assigned_employee_id 
        WHERE u.role = 'employee' 
        GROUP BY u.full_name
    """, conn)

# If there is no data yet, show a friendly message
if df_status.empty and df_employee_tasks.empty:
    st.info("No data available yet. Create some projects and tasks to see your analytics here!")
else:
    # Create two columns for the charts
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Task Status Distribution")
        if not df_status.empty:
            # Custom colors for the status chart
            color_map = {
                "Completed": "#10B981",  # Green
                "In Progress": "#8B5CF6", # Purple
                "Assigned": "#3B82F6",   # Blue
                "Blocked": "#EF4444"     # Red
            }
            
            # Build the Donut chart
            fig_status = px.pie(
                df_status, 
                values='count', 
                names='status', 
                hole=0.5, # Makes it a donut
                color='status',
                color_discrete_map=color_map
            )
            fig_status.update_layout(margin=dict(t=0, b=0, l=0, r=0))
            st.plotly_chart(fig_status, use_container_width=True)
        else:
            st.info("No tasks created yet.")

    with col2:
        st.subheader("Tasks Assigned per Employee")
        if not df_employee_tasks.empty:
            # Build the Bar chart
            fig_emp = px.bar(
                df_employee_tasks, 
                x='Employee', 
                y='Tasks',
                color='Tasks',
                color_continuous_scale="Purples" # Matches your app theme
            )
            fig_emp.update_layout(
                margin=dict(t=0, b=0, l=0, r=0),
                coloraxis_showscale=False # Hides the ugly color bar on the side
            )
            st.plotly_chart(fig_emp, use_container_width=True)
        else:
            st.info("No employees assigned yet.")

    st.divider()
    st.subheader("Recent Activity")
    st.write("*(Placeholder for the progress_updates history table we built earlier)*")