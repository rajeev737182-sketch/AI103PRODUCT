
import streamlit as st
import pickle
import re
import os
import numpy as np
from supabase import create_client

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="AI Product Review Analyzer",
    page_icon="🛍️",
    layout="centered"
)

# ---------------- SUPABASE CONNECTION ----------------
try:
    SUPABASE_URL = st.secrets["SUPABASE_URL"]
    SUPABASE_KEY = st.secrets["SUPABASE_KEY"]
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
except Exception:
    st.error("Supabase connection failed. Please check Streamlit Secrets.")
    st.stop()

# ---------------- SESSION STATE ----------------
if "access_token" not in st.session_state:
    st.session_state.access_token = None

if "refresh_token" not in st.session_state:
    st.session_state.refresh_token = None

# Restore login session after Streamlit reruns
if st.session_state.access_token and st.session_state.refresh_token:
    try:
        supabase.auth.set_session(
            st.session_state.access_token,
            st.session_state.refresh_token
        )
    except Exception:
        st.session_state.access_token = None
        st.session_state.refresh_token = None

# ---------------- LOGIN / SIGNUP PAGE ----------------
if not st.session_state.access_token:

    st.title("🛍️ AI Product Review Analyzer")
    st.write("Smart AI-powered Fake Review Detection & Sentiment Analysis")

    login_tab, signup_tab = st.tabs(["Login", "Create Account"])

    with login_tab:
        st.subheader("Welcome Back!")

        with st.form("login_form"):
            email = st.text_input("Email Address")
            password = st.text_input("Password", type="password")
            login_button = st.form_submit_button("Login")

        if login_button:
            try:
                if not email or not password:
                    st.warning("Please enter email and password.")
                else:
                    response = supabase.auth.sign_in_with_password({
                        "email": email,
                        "password": password
                    })

                    if response.session:
                        st.session_state.access_token = response.session.access_token
                        st.session_state.refresh_token = response.session.refresh_token
                        st.success("Login successful!")
                        st.rerun()

            except Exception as e:
                st.error(f"Login failed: {e}")

    with signup_tab:
        st.subheader("Create Your Account")

        with st.form("signup_form"):
            new_email = st.text_input("Email Address", key="signup_email")
            new_password = st.text_input(
                "Create Password",
                type="password",
                key="signup_password"
            )
            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )
            signup_button = st.form_submit_button("Sign Up")

        if signup_button:
            try:
                if not new_email or not new_password:
                    st.warning("Please fill in all fields.")
                elif new_password != confirm_password:
                    st.error("Passwords do not match.")
                elif len(new_password) < 8:
                    st.warning("Password must be at least 8 characters.")
                else:
                    response = supabase.auth.sign_up({
                        "email": new_email,
                        "password": new_password
                    })

                    if response.session:
                        st.session_state.access_token = response.session.access_token
                        st.session_state.refresh_token = response.session.refresh_token
                        st.success("Account created successfully!")
                        st.rerun()
                    else:
                        st.success(
                            "Account created! Please verify your email "
                            "before logging in."
                        )

            except Exception as e:
                st.error(f"Signup failed: {e}")

    st.stop()

# ---------------- AUTHENTICATED DASHBOARD ----------------
st.title("🛍️ AI Product Review Analyzer")
st.write("Check whether a product review is Fake or Real and analyze its Sentiment.")

if st.button("Logout"):
    try:
        supabase.auth.sign_out()
    finally:
        st.session_state.access_token = None
        st.session_state.refresh_token = None
        st.rerun()

st.divider()

# ---------------- TEXT CLEANING ----------------
def clean_text(text):
    text = str(text).lower()
    text = re.sub(r'[^a-zA-Z\s]', '', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

# ---------------- MODEL LOADING ----------------
def safe_load_pickle(filepath):
    if not os.path.exists(filepath):
        st.error(f"Model file not found: {filepath}")
        st.stop()

    if os.path.getsize(filepath) == 0:
        st.error(f"Model file is empty: {filepath}")
        st.stop()

    with open(filepath, "rb") as f:
        return pickle.load(f)

@st.cache_resource
def load_models():
    base_path = os.path.dirname(os.path.abspath(__file__))

    fake_model = safe_load_pickle(
        os.path.join(base_path, "fake_review_model.pkl")
    )
    fake_tfidf = safe_load_pickle(
        os.path.join(base_path, "fake_review_tfidf.pkl")
    )
    sent_model = safe_load_pickle(
        os.path.join(base_path, "sentiment_model.pkl")
    )
    sent_tfidf = safe_load_pickle(
        os.path.join(base_path, "tfidf_vectorizer.pkl")
    )

    return fake_model, fake_tfidf, sent_model, sent_tfidf

fake_model, fake_tfidf, sent_model, sent_tfidf = load_models()

# ---------------- REVIEW ANALYSIS ----------------
with st.form("review_form"):
    product_name = st.text_input(
        "Product Name",
        placeholder="Example: Apple iPhone 15"
    )

    user_review = st.text_area(
        "Enter your product review",
        placeholder="Write your review here..."
    )

    submit_button = st.form_submit_button("Analyze Review")

if submit_button:
    if not product_name.strip() or not user_review.strip():
        st.warning("Please enter both Product Name and Review.")
    else:
        cleaned_rev = clean_text(user_review)

        fake_vec = fake_tfidf.transform([user_review])
        fake_pred = fake_model.predict(fake_vec)[0]

        sent_vec = sent_tfidf.transform([cleaned_rev])
        sent_pred = sent_model.predict(sent_vec)[0]

        st.subheader(f"📦 Product: {product_name}")
        st.caption(f"Review: {user_review}")

        st.subheader("📊 Analysis Results")

        col1, col2 = st.columns(2)

        with col1:
            st.info("Review Authenticity")
            if fake_pred == "Fake":
                st.error(f"🚨 {fake_pred} Review")
            else:
                st.success(f"✅ {fake_pred} Review")

        with col2:
            st.info("Review Sentiment")
            if sent_pred == "Positive":
                st.success(f"😊 {sent_pred}")
            elif sent_pred == "Negative":
                st.error(f"😞 {sent_pred}")
            else:
                st.warning(f"😐 {sent_pred}")

        if hasattr(sent_model, "predict_proba"):
            probs = sent_model.predict_proba(sent_vec)[0]
            scores = " | ".join(
                f"{c}: {p*100:.1f}%"
                for c, p in zip(sent_model.classes_, probs)
            )
            st.caption(f"Model Confidence: {scores}")
