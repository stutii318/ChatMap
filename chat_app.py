"""
CHATMAP — Chat Analytics Web Application
========================================
An interactive chat analytics platform that processes exported chat files to extract 
comprehensive user behaviour insights.

Features:
  • Data parsing, cleaning, and statistical analysis pipeline
  • Interactive visualization of message counts, timelines, and word frequencies
  • Sentiment analysis, response time tracking, and user behavior patterns
  • Multi-chat comparison and export capabilities

Install: pip install streamlit pandas matplotlib wordcloud emoji textblob openpyxl reportlab
Run: python -m streamlit run chat_app.py
"""

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from wordcloud import WordCloud
import emoji
import re
from collections import Counter
from datetime import datetime, timedelta
from textblob import TextBlob
import io
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
import os

# ── Configuration ─────────────────────────────────────────────────────────────

st.set_page_config(page_title="Chat Analyzer", layout="wide", initial_sidebar_state="expanded")

TIMESTAMP_RE = re.compile(
    r"^\[?(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4}),\s*(\d{1,2}:\d{2}(?::\d{2})?(?:\s?[APap][Mm])?)\s*\]?\s*-?\s*"
)

STOP_WORDS = {
    "the","and","to","a","of","in","is","it","you","that","he","she","was",
    "for","on","are","as","with","his","they","at","be","this","from","or",
    "an","have","had","but","not","what","all","were","when","we","there",
    "can","said","each","do","how","their","time","if","will","way","about",
    "many","then","them","would","so","these","some","her","into","has","more",
    "two","like","him","see","number","no","could","my","than","been","call",
    "who","did","get","come","made","may","part","i","me","am","just","up",
    "out","your","our","also","its","yes","ok","okay","oh","ah","hi","hey",
    "yeah","yep","nope","lol","haha","hahaha","actually","really","very",
    "https","http","www","omitted","media","null","message","deleted",
}

PALETTE = ["#FF6B6B","#FFD93D","#6BCB77","#4D96FF","#C77DFF","#F4A261","#2EC4B6","#E76F51","#A8DADC","#457B9D"]


# ── Parsing Functions ─────────────────────────────────────────────────────────

def parse_chat(filepath_or_text) -> pd.DataFrame:
    """Parse a WhatsApp export into a DataFrame."""
    records = []
    current = None
    
    try:
        if isinstance(filepath_or_text, str) and os.path.isfile(filepath_or_text):
            with open(filepath_or_text, encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()
        else:
            lines = filepath_or_text.split('\n') if isinstance(filepath_or_text, str) else []
    except:
        return pd.DataFrame()

    for line in lines:
        line = line.strip()
        m = TIMESTAMP_RE.match(line)
        if m:
            if current:
                records.append(current)
            rest = line[m.end():]
            if ": " in rest:
                sender, message = rest.split(": ", 1)
            else:
                sender, message = "System", rest

            date_str = m.group(1) + " " + m.group(2)
            try:
                dt = pd.to_datetime(date_str, dayfirst=True)
            except:
                dt = pd.NaT

            current = {"datetime": dt, "sender": sender.strip(), "message": message.strip()}
        elif current:
            current["message"] += " " + line

    if current:
        records.append(current)

    df = pd.DataFrame(records)
    if df.empty:
        return df

    df.dropna(subset=["datetime"], inplace=True)
    df = df[~df["sender"].isin(["System"])]
    df = df[~df["message"].str.contains(r"<Media omitted>|Messages and calls are end-to-end", na=False)]
    
    df["date"] = df["datetime"].dt.date
    df["hour"] = df["datetime"].dt.hour
    df["weekday"] = df["datetime"].dt.day_name()
    df["month"] = df["datetime"].dt.to_period("M").astype(str)
    
    return df.reset_index(drop=True)


def get_sentiment(text):
    """Get sentiment polarity (-1 to 1)."""
    try:
        return TextBlob(text).sentiment.polarity
    except:
        return 0


def get_response_times(df):
    """Calculate average response time per user."""
    df_sorted = df.sort_values("datetime")
    response_times = {}
    
    for sender in df["sender"].unique():
        user_msgs = df_sorted[df_sorted["sender"] == sender]
        times = []
        for i in range(1, len(user_msgs)):
            time_diff = (user_msgs.iloc[i]["datetime"] - user_msgs.iloc[i-1]["datetime"]).total_seconds()
            if 0 < time_diff < 86400:  # 0 to 24 hours
                times.append(time_diff / 60)  # Convert to minutes
        
        if times:
            response_times[sender] = {
                "avg_minutes": sum(times) / len(times),
                "min_minutes": min(times),
                "max_minutes": max(times),
                "count": len(times)
            }
    
    return response_times


def get_top_words(df, n=30):
    """Get top words."""
    all_text = " ".join(df["message"].str.lower())
    words = re.findall(r"\b[a-z]{3,}\b", all_text)
    filtered = [w for w in words if w not in STOP_WORDS]
    return Counter(filtered).most_common(n)


def get_sentiment_score(df):
    """Get sentiment scores per user."""
    sentiments = {}
    for sender in df["sender"].unique():
        user_msgs = df[df["sender"] == sender]["message"]
        scores = [get_sentiment(msg) for msg in user_msgs]
        sentiments[sender] = {
            "avg": sum(scores) / len(scores) if scores else 0,
            "positive": sum(1 for s in scores if s > 0.1),
            "neutral": sum(1 for s in scores if -0.1 <= s <= 0.1),
            "negative": sum(1 for s in scores if s < -0.1)
        }
    return sentiments


# ── UI Layout ─────────────────────────────────────────────────────────────────

st.title("🗺️ ChatMap — Conversation Intelligence")
st.markdown("**Map Your Chat Patterns • Understand Dynamics • Extract Insights**")
st.markdown("---")

# Sidebar
with st.sidebar:
    st.header("�️ ChatMap")
    st.markdown("**Chat Pattern Analysis Platform**")
    st.markdown("---")
    st.header("⚙️ Configuration")
    analysis_type = st.radio("Analysis Type", ["Single Chat", "Compare Chats"])
    st.markdown("---")
    
dfs = {}
chat_names = {}

if analysis_type == "Single Chat":
    with st.sidebar:
        st.subheader("Upload Chat")
    
    uploaded_file = st.file_uploader("Choose a chat file (.txt)", type="txt", key="single")
    
    if uploaded_file:
        df = parse_chat(uploaded_file.read().decode("utf-8", errors="ignore"))
        
        if not df.empty:
            dfs["Chat"] = df
            chat_names["Chat"] = uploaded_file.name
        else:
            st.error("❌ Could not parse chat file. Check the format.")

else:  # Compare Chats
    with st.sidebar:
        st.subheader("Upload Multiple Chats")
        num_chats = st.number_input("Number of chats to compare", 2, 5, 2)
    
    for i in range(num_chats):
        uploaded_file = st.file_uploader(f"Chat {i+1} (.txt)", type="txt", key=f"chat_{i}")
        if uploaded_file:
            df = parse_chat(uploaded_file.read().decode("utf-8", errors="ignore"))
            if not df.empty:
                dfs[f"Chat {i+1}"] = df
                chat_names[f"Chat {i+1}"] = uploaded_file.name


# ── Analysis Section ─────────────────────────────────────────────────────────

if dfs:
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 Message Analytics", 
        "💭 Sentiment Analysis", 
        "⏱️ Response Times", 
        "🔤 Content Analysis", 
        "📥 Export & Reports"
    ])
    
    with tab1:
        st.header("📊 Message Statistics & Timeline Analysis")
        st.markdown("Comprehensive message counts, user activity patterns, and temporal trends")
        
        for chat_name, df in dfs.items():
            st.subheader(f"{chat_name}: {chat_names[chat_name]}")
            
            col1, col2, col3, col4, col5 = st.columns(5)
            with col1:
                st.metric("Total Messages", f"{len(df):,}")
            with col2:
                st.metric("Participants", df["sender"].nunique())
            with col3:
                st.metric("Date Range", f"{df['date'].min()} to {df['date'].max()}")
            with col4:
                days = (pd.to_datetime(df['date'].max()) - pd.to_datetime(df['date'].min())).days + 1
                st.metric("Days", days)
            with col5:
                st.metric("Avg/Day", f"{len(df) / days:.1f}")
            
            # Most active users
            col1, col2 = st.columns(2)
            
            with col1:
                user_counts = df["sender"].value_counts().head(10)
                fig, ax = plt.subplots(figsize=(8, 4))
                ax.barh(user_counts.index, user_counts.values, color=PALETTE[:len(user_counts)])
                ax.set_xlabel("Messages")
                ax.set_title("👤 Most Active Users")
                ax.invert_yaxis()
                st.pyplot(fig, use_container_width=True)
            
            with col2:
                # Messages per hour
                hour_counts = df["hour"].value_counts().sort_index()
                hours = list(range(24))
                vals = [hour_counts.get(h, 0) for h in hours]
                
                fig, ax = plt.subplots(figsize=(8, 4))
                ax.bar(range(24), vals, color="#4D96FF")
                ax.set_xlabel("Hour of Day")
                ax.set_ylabel("Messages")
                ax.set_title("🕐 Hourly Activity Distribution")
                ax.set_xticks(range(0, 24, 2))
                st.pyplot(fig, use_container_width=True)
            
            # Weekday distribution
            order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
            wd = df["weekday"].value_counts().reindex(order, fill_value=0)
            
            fig, ax = plt.subplots(figsize=(10, 4))
            ax.bar(wd.index, wd.values, color="#6BCB77")
            ax.set_ylabel("Messages")
            ax.set_title("📆 Messages by Weekday")
            plt.xticks(rotation=45)
            st.pyplot(fig, use_container_width=True)
    
    with tab2:
        st.header("💭 Sentiment Analysis & Behaviour Insights")
        st.markdown("Analyze emotional tone and sentiment distribution across participants")
        
        for chat_name, df in dfs.items():
            st.subheader(f"{chat_name}")
            
            sentiments = get_sentiment_score(df)
            
            df_sentiment = pd.DataFrame(sentiments).T
            df_sentiment["avg"] = df_sentiment["avg"].round(3)
            
            col1, col2 = st.columns([1, 2])
            
            with col1:
                st.write("**Sentiment Scores (-1 to 1)**")
                st.dataframe(df_sentiment, use_container_width=True)
            
            with col2:
                fig, axes = plt.subplots(1, 2, figsize=(12, 4))
                
                # Sentiment scores
                scores = df_sentiment["avg"].sort_values(ascending=True)
                colors_sent = ["#FF6B6B" if s < 0 else "#6BCB77" if s > 0 else "#FFD93D" for s in scores]
                axes[0].barh(scores.index, scores.values, color=colors_sent)
                axes[0].axvline(0, color="black", linestyle="--", linewidth=1)
                axes[0].set_xlabel("Sentiment Polarity")
                axes[0].set_title("Avg Sentiment by User")
                
                # Sentiment distribution
                for sender in df_sentiment.index:
                    pos = df_sentiment.loc[sender, "positive"]
                    neu = df_sentiment.loc[sender, "neutral"]
                    neg = df_sentiment.loc[sender, "negative"]
                    axes[1].bar(sender, pos, label="Positive" if sender == df_sentiment.index[0] else "")
                    axes[1].bar(sender, neu, bottom=pos, label="Neutral" if sender == df_sentiment.index[0] else "")
                    axes[1].bar(sender, neg, bottom=pos+neu, label="Negative" if sender == df_sentiment.index[0] else "")
                
                axes[1].set_ylabel("Message Count")
                axes[1].set_title("Sentiment Distribution")
                axes[1].legend()
                plt.tight_layout()
                st.pyplot(fig, use_container_width=True)
    
    with tab3:
        st.header("⏱️ Response Time Analysis")
        st.markdown("Measure and visualize communication patterns and response behaviour")
        
        for chat_name, df in dfs.items():
            st.subheader(f"{chat_name}")
            
            response_times = get_response_times(df)
            
            if response_times:
                df_response = pd.DataFrame(response_times).T
                df_response = df_response[["avg_minutes", "min_minutes", "max_minutes"]].round(2)
                
                col1, col2 = st.columns([1, 2])
                
                with col1:
                    st.write("**Response Times (minutes)**")
                    st.dataframe(df_response, use_container_width=True)
                
                with col2:
                    fig, ax = plt.subplots(figsize=(8, 4))
                    avg_times = df_response["avg_minutes"].sort_values(ascending=True)
                    ax.barh(avg_times.index, avg_times.values, color="#4D96FF")
                    ax.set_xlabel("Minutes")
                    ax.set_title("Avg Response Time by User")
                    st.pyplot(fig, use_container_width=True)
            else:
                st.info("Not enough data for response time analysis.")
    
    with tab4:
        st.header("🔤 Content Analysis & Word Frequencies")
        st.markdown("Extract and visualize the most frequently used words, phrases, and communication patterns")
        
        for chat_name, df in dfs.items():
            st.subheader(f"{chat_name}")
            
            top_words_list = get_top_words(df, 20)
            
            col1, col2 = st.columns(2)
            
            with col1:
                if top_words_list:
                    words, counts = zip(*top_words_list)
                    fig, ax = plt.subplots(figsize=(8, 5))
                    ax.barh(list(words), list(counts), color="#C77DFF")
                    ax.set_xlabel("Frequency")
                    ax.set_title("📊 Top 20 Words")
                    ax.invert_yaxis()
                    st.pyplot(fig, use_container_width=True)
            
            with col2:
                # Word cloud
                all_text = " ".join(df["message"].str.lower())
                words_only = " ".join(w for w in re.findall(r"\b[a-z]{3,}\b", all_text) if w not in STOP_WORDS)
                
                if words_only:
                    wc = WordCloud(width=400, height=300, background_color="white", colormap="tab10").generate(words_only)
                    fig, ax = plt.subplots(figsize=(6, 4))
                    ax.imshow(wc, interpolation="bilinear")
                    ax.axis("off")
                    ax.set_title("☁️ Word Cloud")
                    st.pyplot(fig, use_container_width=True)
    
    with tab5:
        st.header("📥 Export Analysis Reports")
        st.markdown("Download cleaned data and comprehensive analytics reports in CSV or Excel format")
        
        for chat_name, df in dfs.items():
            st.subheader(f"{chat_name}")
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Export as CSV
                csv = df[["datetime", "sender", "message"]].to_csv(index=False)
                st.download_button(
                    label="📄 Download CSV",
                    data=csv,
                    file_name=f"{chat_name}_export.csv",
                    mime="text/csv"
                )
            
            with col2:
                # Export as Excel
                output = io.BytesIO()
                with pd.ExcelWriter(output, engine="openpyxl") as writer:
                    df[["datetime", "sender", "message"]].to_excel(writer, sheet_name="Messages", index=False)
                    
                    # Stats sheet
                    stats_data = {
                        "Metric": ["Total Messages", "Participants", "Start Date", "End Date", "Avg/Day"],
                        "Value": [
                            len(df),
                            df["sender"].nunique(),
                            str(df["date"].min()),
                            str(df["date"].max()),
                            f"{len(df) / ((pd.to_datetime(df['date'].max()) - pd.to_datetime(df['date'].min())).days + 1):.1f}"
                        ]
                    }
                    pd.DataFrame(stats_data).to_excel(writer, sheet_name="Statistics", index=False)
                
                st.download_button(
                    label="📊 Download Excel",
                    data=output.getvalue(),
                    file_name=f"{chat_name}_export.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
else:
    st.info("👈 **Upload a WhatsApp chat file (.txt export)** to begin analyzing user behaviour and extract insights")
