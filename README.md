# 🛡️ SentinelStream — Real-Time Sentiment Intelligence Platform

<div align="center">

**A production-ready streaming NLP system that collects social media posts, analyzes sentiment in real time, and displays insights on a live dashboard.**

[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776ab?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-ff4b4b?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io)
[![NLP](https://img.shields.io/badge/NLP-VADER%20%2B%20RoBERTa-00d2ff?style=for-the-badge)](https://huggingface.co)

*Master's Level Project — M2 Data Science & Artificial Intelligence*

</div>

---

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Features](#features)
- [Module Documentation](#module-documentation)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Testing](#testing)
- [Technologies](#technologies)
- [Project Structure](#project-structure)

---

## Overview

**SentinelStream** is a complete end-to-end sentiment intelligence platform that demonstrates expertise in:

| Domain | Implementation |
|--------|---------------|
| 🐍 Python Programming | Async/await, OOP, type hints, dataclasses |
| 🗣️ Natural Language Processing | VADER + Transformer (RoBERTa) dual-model system |
| ⚙️ Data Engineering | Modular ETL pipeline, producer-consumer pattern |
| 🌊 Real-Time Streaming | Async queue-based pipeline with concurrent workers |
| 📊 Data Visualization | Plotly charts, word clouds, Streamlit dashboard |
| 🏗️ System Architecture | Clean separation of concerns, abstract interfaces |

The platform monitors configurable topics (e.g., "Tesla", "Bitcoin", "AI") across Reddit and Twitter, processes each post through a multi-stage NLP pipeline, and presents real-time analytics on a premium dashboard.

---

## Architecture

```
                    ┌─────────────────┐
                    │   Social Media  │
                    │  Reddit / X /   │
                    │     Demo        │
                    └───────┬─────────┘
                            │
                    ╔═══════▼═════════╗
                    ║  Data Producer  ║
                    ║  (collectors)   ║
                    ╚═══════╤═════════╝
                            │
                    ┌───────▼─────────┐
                    │  asyncio.Queue  │
                    │  (streaming)    │
                    └───────┬─────────┘
                            │
               ╔════════════▼════════════╗
               ║    Data Consumer        ║
               ║  ┌────────────────────┐ ║
               ║  │ Text Preprocessor  │ ║
               ║  │ lowercasing, URLs, │ ║
               ║  │ emojis, stopwords  │ ║
               ║  └────────┬───────────┘ ║
               ║  ┌────────▼───────────┐ ║
               ║  │ Sentiment Analyzer │ ║
               ║  │ VADER / RoBERTa    │ ║
               ║  └────────┬───────────┘ ║
               ╚═══════════╤═════════════╝
                            │
                    ┌───────▼─────────┐
                    │    SQLite DB    │
                    │   (WAL mode)    │
                    └───────┬─────────┘
                            │
               ╔════════════▼════════════╗
               ║   Analytics Engine      ║
               ║  distribution, trends,  ║
               ║  anomaly detection      ║
               ╚════════════╤════════════╝
                            │
               ┌────────────▼────────────┐
               │   Streamlit Dashboard   │
               │  KPIs, charts, feed,    │
               │  word cloud, alerts     │
               └─────────────────────────┘
```

**Data Flow (Mermaid):**

```mermaid
graph TD
    A[Social Media APIs] -->|Reddit / Twitter / Demo| B[Data Producers]
    B -->|Raw Posts| C[asyncio.Queue]
    C -->|Dequeue| D[Data Consumers]
    D --> E[Text Preprocessor]
    E --> F[Sentiment Analyzer<br>VADER / RoBERTa]
    F -->|label + score| G[(SQLite Database)]
    G --> H[Analytics Engine]
    H -->|JSON data| I[Streamlit Dashboard]
    
    style A fill:#312e81,color:#e0e0e0,stroke:#818cf8
    style C fill:#1e1e2f,color:#e0e0e0,stroke:#6366f1
    style G fill:#1e1e2f,color:#e0e0e0,stroke:#10b981
    style I fill:#1e1e2f,color:#e0e0e0,stroke:#f472b6
```

---

## Features

### Core Features
- ✅ **Multi-source data ingestion** — Reddit, Twitter/X, and Demo mode
- ✅ **Real-time streaming pipeline** — async producer-consumer architecture
- ✅ **NLP preprocessing** — URL/emoji/mention removal, stopwords, tokenization, lemmatization
- ✅ **Dual sentiment models** — VADER (fast) + RoBERTa Transformer (accurate)
- ✅ **Persistent storage** — SQLite with WAL mode for concurrent reads/writes
- ✅ **Live analytics** — sentiment distribution, trends, volume, word frequencies
- ✅ **Premium dashboard** — dark-mode Streamlit with Plotly charts and auto-refresh

### Bonus Features
- 🏆 **Anomaly detection** — z-score based sentiment spike detection
- 🏆 **Multi-keyword comparison** — side-by-side sentiment per topic
- 🏆 **Sentiment alerts** — visual alerts for positive/negative spikes
- 🏆 **Demo mode** — full pipeline demonstration without any API keys

### Dashboard Panels
| Panel | Description |
|-------|------------|
| 📈 KPI Cards | Total posts, avg sentiment, positive rate, posts/min |
| 🎯 Sentiment Donut | Distribution of positive/negative/neutral |
| 📉 Trend Line | Sentiment score evolution over time |
| 📊 Volume Bar Chart | Message volume per minute |
| ☁️ Word Cloud | Trending terms visualisation |
| 🔀 Keyword Comparison | Cross-topic sentiment analysis |
| 🚨 Anomaly Alerts | Detected sentiment spikes |
| 📝 Live Feed | Real-time stream of analysed posts |

---

## Module Documentation

### `config/` — Configuration
Centralized settings loaded from `.env` with dataclass-based structure. Supports Reddit,
Twitter, and general pipeline parameters.

### `data_ingestion/` — Data Collection
- `BaseCollector` — Abstract interface all collectors implement
- `RedditCollector` — PRAW-based Reddit streaming with deduplication
- `TwitterCollector` — Tweepy-based Twitter v2 search with rate-limit handling
- `DemoCollector` — Synthetic post generator with 45 realistic templates

### `streaming/` — Streaming Pipeline
- `DataProducer` — Wraps collectors, pushes raw posts into `asyncio.Queue`
- `DataConsumer` — Multi-worker processor: preprocess → analyze → store
- `StreamingPipeline` — Orchestrator wiring all components together

### `preprocessing/` — Text Preprocessing
Configurable chain: lowercase → URL removal → emoji removal → mention removal →
hashtag cleaning → stopword removal → tokenization → optional spaCy lemmatization.

### `sentiment_model/` — Sentiment Analysis
- `VaderAnalyzer` — Lexicon-based, optimised for social media (no GPU)
- `TransformerAnalyzer` — HuggingFace RoBERTa fine-tuned on 124M tweets

### `database/` — Data Storage
SQLite manager with WAL mode, indexed schema, and 9 analytical query methods.

### `analytics/` — Analytics Engine
Aggregation layer computing dashboard data, z-score anomaly detection,
and keyword comparison.

### `dashboard/` — Live Dashboard
Streamlit app with premium dark-mode CSS, Plotly charts, word cloud,
auto-refresh, and sidebar controls.

---

## Installation

### Prerequisites
- **Python 3.10+**
- **pip** package manager

### Step 1: Clone the repository
```bash
git clone <repository-url>
cd "SentinelStream - Real-Time Sentiment Intelligence Platform"
```

### Step 2: Create a virtual environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### Step 3: Install dependencies
```bash
pip install -r requirements.txt
```

### Step 4 (Optional): Download spaCy model for lemmatization
```bash
python -m spacy download en_core_web_sm
```

---

## Configuration

Copy the example environment file and edit as needed:

```bash
cp .env.example .env
```

### Key Settings

| Variable | Description | Default |
|----------|-------------|---------|
| `DATA_SOURCE` | `demo`, `reddit`, `twitter`, or `all` | `demo` |
| `KEYWORDS` | Comma-separated topics to monitor | `Tesla,Bitcoin,AI` |
| `SENTIMENT_MODEL` | `vader` or `transformer` | `vader` |
| `DATABASE_PATH` | SQLite database file path | `data/sentinelstream.db` |
| `DASHBOARD_REFRESH_SECONDS` | Auto-refresh interval | `3` |

### API Keys (Optional)
For Reddit: set `REDDIT_CLIENT_ID` and `REDDIT_CLIENT_SECRET`.  
For Twitter: set `TWITTER_BEARER_TOKEN`.  
Without API keys, the system automatically falls back to demo mode.

---

## Usage

### 🚀 Quick Start (Demo Mode)
No API keys needed — runs with synthetic data:

```bash
# Start pipeline + dashboard together
python main.py all --demo

# Or separately:
python main.py demo          # Terminal 1: Start pipeline
streamlit run dashboard/app.py  # Terminal 2: Start dashboard
```

### Production Mode (with APIs)
```bash
# Configure .env with your API keys, then:
python main.py pipeline      # Start data collection
python main.py dashboard     # Launch dashboard (separate terminal)
```

### Available Commands
```
python main.py pipeline    Start the data collection & processing pipeline
python main.py dashboard   Launch the Streamlit dashboard
python main.py demo        Start pipeline in demo mode
python main.py all         Pipeline + dashboard together
python main.py all --demo  Pipeline (demo) + dashboard together
```

---

## Testing

Run the full test suite:

```bash
python -m pytest tests/ -v
```

Run specific test modules:

```bash
python -m pytest tests/test_preprocessing.py -v   # Text cleaning tests
python -m pytest tests/test_sentiment.py -v        # VADER model tests
python -m pytest tests/test_database.py -v         # Database tests
python -m pytest tests/test_pipeline.py -v         # Integration tests
```

---

## Technologies

| Category | Technology | Purpose |
|----------|-----------|---------|
| Language | Python 3.10+ | Core implementation |
| NLP | VADER, HuggingFace Transformers | Sentiment analysis |
| NLP | spaCy, NLTK | Preprocessing, lemmatization |
| Streaming | asyncio, asyncio.Queue | Real-time data pipeline |
| Database | SQLite (WAL mode) | Persistent storage |
| Dashboard | Streamlit | Web-based UI |
| Visualization | Plotly, Matplotlib, WordCloud | Charts and graphics |
| APIs | PRAW (Reddit), Tweepy (Twitter) | Data collection |
| Testing | pytest, pytest-asyncio | Test framework |
| Config | python-dotenv | Environment management |

---

## Project Structure

```
SentinelStream/
│
├── config/
│   ├── __init__.py
│   └── settings.py              # Centralized configuration
│
├── data_ingestion/
│   ├── __init__.py
│   ├── base_collector.py        # Abstract collector interface + Post dataclass
│   ├── reddit_collector.py      # Reddit API collector (PRAW)
│   ├── twitter_collector.py     # Twitter API collector (Tweepy)
│   └── demo_collector.py        # Synthetic data generator
│
├── streaming/
│   ├── __init__.py
│   ├── producer.py              # Data producer (collectors → queue)
│   ├── consumer.py              # Data consumer (queue → NLP → DB)
│   └── pipeline.py              # Pipeline orchestrator
│
├── preprocessing/
│   ├── __init__.py
│   └── text_preprocessor.py     # Text cleaning pipeline
│
├── sentiment_model/
│   ├── __init__.py
│   ├── base_analyzer.py         # Abstract analyzer interface
│   ├── vader_analyzer.py        # VADER sentiment model
│   └── transformer_analyzer.py  # RoBERTa transformer model
│
├── database/
│   ├── __init__.py
│   └── db_manager.py            # SQLite database manager
│
├── analytics/
│   ├── __init__.py
│   └── analytics_engine.py      # Real-time analytics + anomaly detection
│
├── dashboard/
│   ├── __init__.py
│   └── app.py                   # Streamlit dashboard
│
├── tests/
│   ├── __init__.py
│   ├── test_preprocessing.py    # Preprocessing unit tests
│   ├── test_sentiment.py        # Sentiment model tests
│   ├── test_database.py         # Database tests
│   └── test_pipeline.py         # Integration tests
│
├── main.py                      # CLI entry point
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment variable template
├── .gitignore                   # Git ignore rules
└── README.md                    # This file
```

---

<div align="center">

**Built with ❤️ for M2 Data Science & AI**

</div>
