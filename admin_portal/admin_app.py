"""Smart Campus Canteen - Admin portal.

Run from the project root (the folder that contains app.py):

    streamlit run admin_portal/admin_app.py --server.port 8502
"""

import streamlit as st

import auth
import ui
import view_analytics
import view_food
import view_sales
import view_shops

st.set_page_config(
    page_title="Canteen Admin",
    page_icon=":material/admin_panel_settings:",
    layout="wide",
    initial_sidebar_state="expanded",
)
ui.inject_theme()


# ==================================================
# Login / sign up screen
# ==================================================

def auth_screen():
    _, centre, _ = st.columns([1, 1.5, 1])
    with centre:
        ui.login_hero()

        with st.container(border=True, key="login_card"):
            login_tab, signup_tab = st.tabs(["Log in", "Sign up"])

            with login_tab:
                with st.form("login_form", border=False):
                    username = st.text_input("Username", key="login_username")
                    password = st.text_input("Password", type="password", key="login_password")
                    submitted = st.form_submit_button(
                        "Log in", type="primary", width="stretch", key="login_submit"
                    )
                if submitted:
                    user, error = auth.authenticate(username, password)
                    if user:
                        auth.login(user)
                        st.rerun()
                    else:
                        st.error(error)

            with signup_tab:
                st.caption("New admin accounts need the access code from the canteen office.")
                with st.form("signup_form", border=False):
                    full_name = st.text_input("Full name", key="signup_name")
                    new_username = st.text_input("Choose a username", key="signup_username")
                    new_password = st.text_input(
                        "Password", type="password", key="signup_password",
                        help="At least 8 characters, with a letter and a number.",
                    )
                    confirm = st.text_input(
                        "Confirm password", type="password", key="signup_confirm"
                    )
                    code = st.text_input(
                        "Admin access code", type="password", key="signup_code"
                    )
                    created = st.form_submit_button(
                        "Create admin account", type="primary", width="stretch",
                        key="signup_submit",
                    )
                if created:
                    errors = auth.create_admin(
                        full_name, new_username, new_password, confirm, code
                    )
                    if errors:
                        for message in errors:
                            st.error(message)
                    else:
                        st.success("Account created. Switch to the Log in tab to sign in.")


# ==================================================
# Gate: nothing below runs unless an admin is signed in
# ==================================================

user = auth.current_admin()
if user is None:
    auth_screen()
    st.stop()

ui.sidebar_brand(user)

PAGES = {
    "Analytics": (":material/insights:", view_analytics.render),
    "Food items": (":material/restaurant_menu:", view_food.render),
    "Record sales": (":material/point_of_sale:", view_sales.render),
    "Canteens": (":material/storefront:", view_shops.render),
}
page = st.sidebar.radio(
    "Menu",
    list(PAGES),
    format_func=lambda name: f"{PAGES[name][0]} {name}",
    label_visibility="collapsed",
    key="admin_nav",
)

st.sidebar.divider()
if st.sidebar.button("Log out", icon=":material/logout:", width="stretch"):
    auth.logout()
    st.rerun()

if auth.using_default_code():
    st.sidebar.warning(
        "The default sign-up code is in use. Set admin_signup_code in "
        ".streamlit/secrets.toml.",
        icon=":material/warning:",
    )

PAGES[page][1]()
