
import os
import hmac

import streamlit as st
from dotenv import load_dotenv

load_dotenv()


def require_login():

    expected_password = os.getenv("APP_PASSWORD")

    if not expected_password:
        st.error("Application password is not configured.")
        st.stop()

    if st.session_state.get("authenticated", False):

        if st.sidebar.button("Log Out"):
            st.session_state["authenticated"] = False
            st.rerun()

        return

    st.title("AutoReliabilityDB")
    st.caption("Vehicle Maintenance and Reliability Analytics")

    with st.form("login_form"):

        password = st.text_input(
            "Application Password",
            type="password"
        )

        submitted = st.form_submit_button(
            "Log In",
            type="primary"
        )

    if submitted:

        if hmac.compare_digest(
            password.encode("utf-8"),
            expected_password.encode("utf-8")
        ):

            st.session_state["authenticated"] = True
            st.rerun()

        else:

            st.error("Incorrect password.")

    st.stop()
