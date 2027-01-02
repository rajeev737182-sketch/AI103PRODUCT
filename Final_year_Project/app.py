import joblib
import pandas as pd
import streamlit as st
import pickle
import joblib
import re
import os
from supabase import create_client

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="AI Product Review Analyzer",
    page_icon="🛍️",
    layout="wide"
)

# ---------------- PROFESSIONAL CSS ----------------
st.markdown("""
<style>
.stApp {
    background: #0e1117;
    color: #f1f5f9;
}
[data-testid="stSidebar"] {
    background: #151b28;
}
.hero {
    background: linear-gradient(120deg, #172554, #312e81, #164e63);
    padding: 35px;
    border-radius: 18px;
    margin-bottom: 25px;
    border: 1px solid #334155;
}
.hero h1 {
    color: white;
    font-size: 34px;
}
.hero p {
    color: #dbeafe;
    font-size: 16px;
}
.metric-card {
    background: #192334;
    border: 1px solid #334155;
    border-radius: 14px;
    padding: 20px;
    text-align: center;
}
.metric-card h2 {
    color: #60a5fa;
    font-size: 30px;
}
.metric-card p {
    color: #cbd5e1;
    margin-bottom: 0;
}
.section-title {
    color: #93c5fd;
    font-size: 23px;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)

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

if "history" not in st.session_state:
    st.session_state.history = []

# Restore login session
if st.session_state.access_token and st.session_state.refresh_token:
    try:
        supabase.auth.set_session(
            st.session_state.access_token,
            st.session_state.refresh_token
        )
    except Exception:
        st.session_state.access_token = None
        st.session_state.refresh_token = None


# ---------------- SUPABASE HISTORY FUNCTIONS ----------------

def get_current_user_id():
    try:
        user_response = supabase.auth.get_user()

        if user_response and user_response.user:
            return str(user_response.user.id)

        return None

    except Exception as e:
        st.error(f"User authentication error: {e}")
        return None


def load_review_history():
    try:
        user_id = get_current_user_id()

        if not user_id:
            return []

        response = (
            supabase.table("review_history")
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )

        return response.data or []

    except Exception as e:
        st.error(f"History loading error: {e}")
        return []

# ---------------- SAVE REVIEW HISTORY ----------------

def save_review_history(results):

    try:
        user_id = get_current_user_id()

        if not user_id:
            st.error("User not logged in. Please login again.")
            return False

        records = []

        for item in results:
            records.append({
                "user_id": user_id,
                "product_name": item["Product"],
                "review_text": item["Review"],
                "authenticity": item["Authenticity"],
                "sentiment": item["Sentiment"],
                "confidence": item.get("Confidence (%)")
            })

        supabase.table("review_history").insert(records).execute()

        return True

    except Exception as e:
        st.error(f"Database Save Error: {e}")
        return False


# ---------------- LOGIN / SIGNUP ----------------
if not st.session_state.access_token:

    st.markdown("""
    <div class="hero">
        <h1>🛍️ AI Product Review Analyzer</h1>
        <p>Smart AI-powered Fake Review Detection & Sentiment Analysis</p>
        <p>Discover genuine customer opinions with Artificial Intelligence.</p>
    </div>
    """, unsafe_allow_html=True)

    login_tab, signup_tab = st.tabs(["🔐 Login", "📝 Create Account"])

    with login_tab:
        st.subheader("Welcome Back!")

        with st.form("login_form"):
            email = st.text_input("Email Address")
            password = st.text_input("Password", type="password")
            login_button = st.form_submit_button("Login", use_container_width=True)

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
                "Create Password", type="password", key="signup_password"
            )
            confirm_password = st.text_input(
                "Confirm Password", type="password"
            )
            signup_button = st.form_submit_button(
                "Sign Up", use_container_width=True
            )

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

# ---------------- AUTHENTICATED APP ----------------
with st.sidebar:
    st.title("🛍️ AI Analyzer")
    st.caption("AI-Powered Review Intelligence")
    st.divider()

    page = st.radio(
        "Navigation",
        ["🏠 Home", "📊 Dashboard", "🔍 Analyze Review", "ℹ️ About"]
    )

    st.divider()
    st.success("Account: Logged In")

    if st.button("🚪 Logout", use_container_width=True):
        try:
            supabase.auth.sign_out()
        finally:
            st.session_state.access_token = None
            st.session_state.refresh_token = None
            st.session_state.history = []
            st.rerun()

# ---------------- TEXT CLEANING ----------------
def clean_text(text):
    text = str(text).lower()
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

    # Fake Review Model (Pickle)
    fake_model = safe_load_pickle(
        os.path.join(base_path, "fake_review_model.pkl")
    )

    fake_tfidf = safe_load_pickle(
        os.path.join(base_path, "fake_review_tfidf.pkl")
    )

    # New Sentiment Model (Joblib)
    sent_model = joblib.load(
        os.path.join(base_path, "sentiment_model_new.pkl")
    )

    sent_tfidf = joblib.load(
        os.path.join(base_path, "tfidf_vectorizer_new.pkl")
    )

    return fake_model, fake_tfidf, sent_model, sent_tfidf


fake_model, fake_tfidf, sent_model, sent_tfidf = load_models()
# ---------------- HOME PAGE ----------------
if page == "🏠 Home":

    st.markdown("""
    <div class="hero">
        <h1>Welcome to AI Product Review Analyzer 🚀</h1>
        <p>Understand customer opinions. Detect suspicious reviews.
        Make smarter product decisions.</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### What can this system do?")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        <div class="metric-card">
            <h2>🛡️ Fake Review Detection</h2>
            <p>Identify whether a product review is Fake or Real.</p>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div class="metric-card">
            <h2>💬 Sentiment Analysis</h2>
            <p>Classify customer opinions as Positive, Negative or Neutral.</p>
        </div>
        """, unsafe_allow_html=True)

    st.write("")
    st.info("Use the sidebar to open Dashboard or Analyze Review.")

# ---------------- DASHBOARD PAGE ----------------
# ---------------- DASHBOARD PAGE ----------------

elif page == "📊 Dashboard":

    st.title("📊 Project Dashboard")
    st.caption("Overview of all your saved reviews.")

    # Load permanent history from Supabase
    db_history = load_review_history()

    # Convert database records into DataFrame
    history_df = pd.DataFrame(db_history)

    if not history_df.empty:

        total = len(history_df)

        fake_count = (
            history_df["authenticity"].str.lower() == "fake"
        ).sum()

        real_count = (
            history_df["authenticity"].str.lower() == "real"
        ).sum()

        positive = (
            history_df["sentiment"] == "Positive"
        ).sum()

        negative = (
            history_df["sentiment"] == "Negative"
        ).sum()

        neutral = (
            history_df["sentiment"] == "Neutral"
        ).sum()

    else:
        total = fake_count = real_count = 0
        positive = negative = neutral = 0

    # Dashboard Metrics
    c1, c2, c3 = st.columns(3)

    with c1:
        st.markdown(
            f'<div class="metric-card"><h2>{total}</h2>'
            '<p>Total Analyzed</p></div>',
            unsafe_allow_html=True
        )

    with c2:
        st.markdown(
            f'<div class="metric-card"><h2>{fake_count}</h2>'
            '<p>Fake Reviews</p></div>',
            unsafe_allow_html=True
        )

    with c3:
        st.markdown(
            f'<div class="metric-card"><h2>{real_count}</h2>'
            '<p>Real Reviews</p></div>',
            unsafe_allow_html=True
        )

    st.write("")
    st.markdown("### 📈 Sentiment Overview")

    chart_data = {
        "Sentiment": ["Positive", "Negative", "Neutral"],
        "Reviews": [int(positive), int(negative), int(neutral)]
    }

    st.bar_chart(
        chart_data,
        x="Sentiment",
        y="Reviews"
    )

    st.markdown("### 🕒 Recent Analysis History")

    if not history_df.empty:

        display_df = history_df[
            [
                "product_name",
                "review_text",
                "authenticity",
                "sentiment",
                "confidence",
                "created_at"
            ]
        ].copy()

        display_df.columns = [
            "Product",
            "Review",
            "Authenticity",
            "Sentiment",
            "Confidence (%)",
            "Date & Time"
        ]

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info(
            "No reviews analyzed yet. Go to Analyze Review to get started."
        )

# ---------------- ANALYZE REVIEW PAGE ----------------

# ---------------- ANALYZE REVIEW PAGE ----------------

elif page == "🔍 Analyze Review":

    import pandas as pd

    st.title("🔍 AI Product Review Analyzer")
    st.caption("Analyze multiple product reviews in one place.")

    st.markdown("---")

    # Product Name
    product_name = st.text_input(
        "📦 Product Name",
        placeholder="Example: iPhone 15"
    )

    # Multiple Review Input
    st.markdown("### 📝 Paste All Reviews")

    all_reviews = st.text_area(
        "Enter one review per line",
        placeholder=(
            "This product is amazing and works perfectly.\n"
            "Very poor quality, stopped working after two days.\n"
            "Average product, nothing special."
        ),
        height=250
    )

    # Separate reviews by new line
    reviews = [
        line.strip()
        for line in all_reviews.splitlines()
        if line.strip()
    ]

    # Automatic numbering
    if reviews:

        st.markdown("### 🔢 Review Preview")

        for number, review in enumerate(reviews, start=1):

            st.markdown(
                f"**Review {number}:** {review}"
            )

        st.info(f"Total Reviews Entered: {len(reviews)}")

    st.markdown("---")

    # Analyze Button
    if st.button(
        "🚀 Analyze All Reviews",
        use_container_width=True
    ):

        if not product_name.strip():

            st.warning("Please enter Product Name.")

        elif not reviews:

            st.warning("Please paste at least one review.")

        else:

            results = []

            progress = st.progress(0)

            for i, user_review in enumerate(reviews, start=1):

                cleaned_rev = clean_text(user_review)

                # Fake Review Prediction
                fake_vec = fake_tfidf.transform([user_review])

                fake_pred = fake_model.predict(fake_vec)[0]

                # Sentiment Prediction
                sent_vec = sent_tfidf.transform([cleaned_rev])

                sent_pred = sent_model.predict(sent_vec)[0]

                # Sentiment Confidence
                sentiment_confidence = None

                if hasattr(sent_model, "predict_proba"):

                    probabilities = sent_model.predict_proba(
                        sent_vec
                    )[0]

                    sentiment_confidence = round(
                        float(max(probabilities)) * 100,
                        2
                    )

                # Save result
                results.append({

                    "Review No.": i,

                    "Product": product_name.strip(),

                    "Review": user_review,

                    "Authenticity": str(fake_pred),

                    "Sentiment": str(sent_pred),

                    "Confidence (%)": sentiment_confidence

                })

                progress.progress(i / len(reviews))
                progress.empty()

            # Save results permanently in Supabase
            saved = save_review_history(results)

            if saved:
                st.success(
                    f"Successfully analyzed and saved {len(results)} reviews!"
                )
            else:
                st.error(
                    "Analysis completed, but history could not be saved."
                )

            st.markdown("---")

            # Individual Results
            st.markdown("## 📊 Individual Review Results")

            result_df = pd.DataFrame(results)

            st.dataframe(
                result_df,
                use_container_width=True,
                hide_index=True
            )
            # Count Predictions
            fake_count = sum(
                1 for item in results
                if item["Authenticity"].lower() == "fake"
            )

            real_count = sum(
                1 for item in results
                if item["Authenticity"].lower() == "real"
            )

            positive = sum(
                1 for item in results
                if item["Sentiment"].lower() == "positive"
            )

            negative = sum(
                1 for item in results
                if item["Sentiment"].lower() == "negative"
            )

            neutral = sum(
                1 for item in results
                if item["Sentiment"].lower() == "neutral"
            )

            # Overall Dashboard
            st.markdown("## 📈 Overall Analysis")

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Total Reviews",
                len(results)
            )

            c2.metric(
                "Fake Reviews",
                fake_count
            )

            c3.metric(
                "Real Reviews",
                real_count
            )

            st.markdown("### 💬 Sentiment Summary")

            s1, s2, s3 = st.columns(3)

            s1.metric("😊 Positive", positive)

            s2.metric("😞 Negative", negative)

            s3.metric("😐 Neutral", neutral)

            # Download Report
            st.markdown("---")

            st.markdown("## 📥 Download Report")

            csv_data = result_df.to_csv(
                index=False
            ).encode("utf-8-sig")

            st.download_button(
                label="📥 Download CSV Report",

                data=csv_data,

                file_name="product_review_analysis.csv",

                mime="text/csv",

                use_container_width=True
            )

# ---------------- ABOUT PAGE ----------------
elif page == "ℹ️ About":

    st.title("ℹ️ About This Project")

    st.markdown("""
    ### AI Product Review Analyzer

    This project uses Machine Learning and Natural Language Processing
    to analyze product reviews.

    **Main Features**
    - Fake Review Detection
    - Sentiment Analysis
    - Secure Login and Signup
    - Review Analysis Dashboard

    **Technologies Used**
    - Python
    - Streamlit
    - Scikit-learn
    - TF-IDF
    - Supabase Authentication
    """)
