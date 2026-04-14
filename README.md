# ChatMap — Chat Analytics Web Application

**Python · Pandas · Streamlit**

An interactive web platform that maps conversation patterns and extracts user behaviour insights from chat exports.

## Features

✨ **Core Analytics**
- Built an analytics app that processes exported chat files to extract user behaviour insights interactively
- Developed data parsing, cleaning, and statistical analysis pipeline
- Visualized message counts, timelines, and word frequencies

📊 **Key Insights**
- **Message Statistics**: Total messages, participant count, date range, daily averages
- **User Behavior**: Most active users, response patterns, activity timelines
- **Content Analysis**: Top words, word clouds, emoji usage, message length distribution
- **Sentiment Analysis**: Positive/negative/neutral message breakdown per user
- **Response Times**: Average response time analysis between participants
- **Timeline Visualization**: Hourly activity distribution, weekday patterns, monthly trends

🎯 **Functionality**
- Upload and parse WhatsApp .txt exports
- Interactive web interface with tabs for different analysis views
- Multi-chat comparison (analyze 2-5 chats simultaneously)
- Export capabilities (CSV, Excel reports)
- Real-time data processing and visualization

## Installation

```bash
pip install streamlit pandas matplotlib wordcloud emoji textblob reportlab openpyxl
```

## Usage

```bash
python -m streamlit run chat_app.py
```

Then open `http://localhost:8501` in your browser.

## Supported Format

WhatsApp exported chat files (.txt) in the following formats:
- `[DD/MM/YY, HH:MM:SS AM/PM] Sender: message`
- `DD/MM/YY, HH:MM - Sender: message`

## Technologies Used

- **Python**: Core programming language
- **Pandas**: Data manipulation and analysis
- **Streamlit**: Interactive web interface
- **Matplotlib**: Data visualization
- **WordCloud**: Word frequency visualization
- **TextBlob**: Sentiment analysis
- **ReportLab & OpenPyXL**: Export functionality

## Project Structure

```
chat_ana/
├── chat.py           # Original CLI analyzer
├── chat_app.py       # Streamlit web application (ChatMap)
├── _chat.txt         # Sample chat export
└── whatsapp_analysis_output/  # Generated reports
```
