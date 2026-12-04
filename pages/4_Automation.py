import streamlit as st
import auth
import resend
from resend.exceptions import ResendError

# Ensure only owners can see this page
if not st.session_state.get("logged_in") or st.session_state.get("user_role") != "owner":
    st.error("Access Denied. You must be an Owner to view this page.")
    st.stop()

# Add the custom sidebar
auth.render_sidebar()

st.title("⚙️ Automation Control Center")
st.write("Manage your automated email notifications.")

st.divider()

col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("🧪 Test Email Integration")
    st.write("Send a test email to verify your Resend API connection is working.")
    
    test_email = st.text_input("Recipient Email Address (must be your Resend signup email)")
    
    if st.button("Send Test Email", type="primary"):
        if test_email:
            try:
                # Use Streamlit secrets for security
                resend.api_key = st.secrets["RESEND_API_KEY"]
                
                params = {
                    "from": "onboarding@resend.dev",
                    "to": [test_email],
                    "subject": "BusinessFlow: Automation Test",
                    "html": """
                        <h3>🎉 Success!</h3>
                        <p>Your BusinessFlow app is successfully connected to the Resend API.</p>
                        <p>Whenever you assign a task to an employee, they will receive an automated email just like this one.</p>
                    """
                }
                resend.Emails.send(params)
                st.success("Test email sent successfully! Check your inbox.")
            except ResendError as e:
                st.error(f"Failed to send email: {e.message}")
            except Exception as e:
                st.error(f"An error occurred: {e}")
        else:
            st.warning("Please enter an email address.")

with col2:
    st.subheader("🤖 How Automation Works")
    st.info("""
    **Current Active Automations:**
    
    1. **Task Assignment Emails:** 
       Go to the **Tasks** page. When you create a task and assign it to an employee, BusinessFlow automatically fires an API request to Resend. 
       
    2. **Live Progress Updates:**
       When an employee updates their progress (e.g., moves a task from 0% to 50%), it instantly updates the Owner's dashboard.
    
    *Future automations (like SMS alerts or Slack integrations) will be added here!*
    """)