import streamlit as st
import pickle
import re
import os
import numpy as np

# Page setup
st.set_page_config(page_title="AI Product Review Analyzer", page_icon="🛍️", layout="centered")

# Text cleaning function (for Sentiment model)
def clean_text(text):
    text = str(text).lower()
    text = re.sub(r'[^a-zA-Z\s]', '', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

# Safe helper function to load pickle files
def safe_load_pickle(filepath):
    if not os.path.exists(filepath):
        st.error(f"❌ File not found: `{filepath}`")
        st.stop()
    if os.path.getsize(filepath) == 0:
        st.error(f"⚠️ File is empty (0 bytes): `{filepath}`. Please re-run `pickle.dump()` in Jupyter.")
        st.stop()
    with open(filepath, "rb") as f:
        return pickle.load(f)

# Load all models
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

# Streamlit UI
st.title("🛍️ Product Review Analyzer")
st.write("Check whether a product review is **Fake or Real**, and analyze its **Sentiment**.")

# Form with Product Name and Review fields
with st.form(key="review_form", clear_on_submit=True):
    product_name = st.text_input(
        "Product Name:", 
        placeholder="Example: Apple iPhone 15, Nike Running Shoes"
    )
    user_review = st.text_area(
        "Enter your review here:", 
        placeholder="Example: Amazing product! Best quality ever! Everyone should buy it!"
    )
    submit_button = st.form_submit_button("Analyze Review")

# Predict on form submit
if submit_button:
    if product_name.strip() == "" or user_review.strip() == "":
        st.warning("Please enter both the Product Name and a Review to analyze.")
    else:
        # Show Product Name and Review
        st.markdown(f"### 📦 Product: **{product_name}**")
        st.caption(f"**Analyzed Review:** *{user_review}*")
        
        cleaned_rev = clean_text(user_review)
        
        # 1. Fake vs Real prediction
        fake_vec = fake_tfidf.transform([user_review])
        fake_pred = fake_model.predict(fake_vec)[0]
        
        # 2. Sentiment prediction (Direct model prediction)
        sent_vec = sent_tfidf.transform([cleaned_rev])
        sent_pred = sent_model.predict(sent_vec)[0]
        
        # Display results
        st.subheader("📊 Analysis Results:")
        col1, col2 = st.columns(2)
        
        with col1:
            st.info("**Review Authenticity**")
            if fake_pred == "Fake":
                st.error(f"🚨 {fake_pred} Review")
            else:
                st.success(f"✅ {fake_pred} Review")
                
        with col2:
            st.info("**Review Sentiment**")
            if sent_pred == "Positive":
                st.success(f"😊 {sent_pred}")
            elif sent_pred == "Negative":
                st.error(f"😞 {sent_pred}")
            else:
                st.warning(f"😐 {sent_pred}")
                
        # Show probability scores to verify model behavior
        if hasattr(sent_model, "predict_proba"):
            probs = sent_model.predict_proba(sent_vec)[0]
            scores = " | ".join([f"{c}: {p*100:.1f}%" for c, p in zip(sent_model.classes_, probs)])
            st.caption(f"**Model Confidence:** {scores}")
