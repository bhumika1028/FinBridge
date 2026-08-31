# ⚡ FinBridge — AI Financial Copilot & Volatility Advisory for Gig Workers

<div align="center">

![Python](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.0-092E20?logo=django&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?logo=fastapi&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-AI%20Agents-1C3C3C)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

**An intelligent, volatility-adaptive financial operating system and multi-agent AI copilot purpose-built for India's 10M+ gig economy workers (food delivery, ride-hailing, e-commerce transit, and freelancers).**

[Live Demo Walkthrough](#-instant-recruiter-demo--sandbox) • [System Architecture](#-system-architecture) • [Key Features](#-core-features) • [REST API Documentation](#-rest-api--openapi-docs) • [Quickstart](#-installation--setup)

</div>

---

## 📌 Problem Statement & Market Context

Over **10 million informal and gig workers** in India (driving for Uber/Ola or delivering for Zomato/Swiggy/Blinkit/Zepto) face unique financial vulnerabilities:
1. **Income Volatility**: Payouts fluctuate by up to 60% week-on-week, causing traditional fixed monthly SIPs and EMIs to bounce.
2. **Credit Exclusion**: Conventional banking algorithms reject gig workers due to the absence of formal payslips and Form 16.
3. **Zero Safety Net**: High on-road exposure creates existential risk; sudden health emergencies or vehicle breakdowns deplete personal savings into predatory debt traps.

**FinBridge solves this** by parsing raw bank statements and UPI inflows to generate an **Income Volatility Index (IVI)**, **Emergency Survival Runway**, **Volatility-Adaptive Micro-SIP recommendations (₹30–₹100/day)**, and **Multi-Agent AI Advisory** for micro-insurance, fair-credit NBFC matching, and wealth compounding.

---

## 🏗️ System Architecture

FinBridge implements a unified **Starlette Dual-ASGI Architecture**, mounting a high-performance **FastAPI REST API** (`/api`) and a dynamic **Django Full-Stack Application** (`/`) inside a single asynchronous server process.

```mermaid
graph TB
    subgraph Client Layer
        Web[Modern Responsive UI - Tailwind / Satoshi]
        Swagger[Interactive OpenAPI Swagger / ReDoc]
        Mobile[Mobile & Partner Integrations]
    end

    subgraph Dual ASGI Gateway [Starlette ASGI / Uvicorn]
        Router{Route Dispatcher}
        Router -->|/api/*| FastAPI[FastAPI Async REST API]
        Router -->|/*| Django[Django 5.0 Core Engine]
    end

    subgraph Data & Analytics Layer
        MLEngine[Pandas / NumPy ML Engine]
        CSVParser[Fuzzy Statement Ingestion Engine]
        DB[(SQLite / PostgreSQL ORM)]
        Supabase[(Supabase Remote Statement Links)]
    end

    subgraph Multi-Agent AI Advisory Layer
        HealthAgent[🏥 Health & Micro-Insurance Agent]
        InvestAgent[📈 Micro-SIP & Wealth Agent]
        LoanAgent[💳 NBFC Loan & Credit Agent]
    end

    subgraph AI Orchestration & Fallback
        Gemini[Google Gemini 1.5 Flash]
        OpenRouter[OpenRouter Multi-Model Fallback]
        DomainKB[Offline Expert Domain Fallback]
    end

    Web --> Router
    Swagger --> FastAPI
    Mobile --> FastAPI
    FastAPI --> DB
    Django --> DB
    Django --> MLEngine
    FastAPI --> MLEngine
    MLEngine --> CSVParser
    Django --> HealthAgent & InvestAgent & LoanAgent
    HealthAgent & InvestAgent & LoanAgent --> Gemini --> OpenRouter --> DomainKB
```

---

## ⚡ Core Features

### 1. 📊 Volatility & Cash Flow Analytics Engine
- **Income Volatility Index (IVI)**: Quantifies cash-flow uncertainty ($0–100$) using standard deviation of weekly net inflows and discretionary ratios.
- **Emergency Survival Runway**: Dynamically computes how many months and exact days the worker's family can survive without delivery income.
- **Automated Gig Platform Attribution**: Detects credit transfers from **Zomato, Swiggy, Blinkit, Zepto, Uber, Ola, Urban Company, and Amazon Flex**.
- **Merchant Categorization**: Regex-driven auto-tagging for Indian merchants (HPCL/BPCL petrol, Bescom/Jio utilities, DMart groceries, bike repairs).

### 2. 🤖 Multi-Agent AI Advisory Hub (Bilingual & Resilient)
- **🏥 Health & Micro-Insurance Copilot**:
  - Recommends zero-copay family floaters and government micro-insurance (**PMSBY @ ₹20/year for ₹2L accidental cover**, Ayushman Bharat PM-JAY, e-Shram portal guidance).
  - Answers complex health questions bilingually (Hindi + English) with structured UI recommendation cards.
- **📈 Volatility-Adaptive Investment Copilot**:
  - Replaces rigid monthly commitments with **Daily Micro-SIPs (₹30–₹100/day)** into Nifty 50 Index Funds and Gold ETFs.
  - Interactive live SIP calculator with dynamic Chart.js compounding projections.
- **💳 Loan & NBFC Eligibility Copilot**:
  - Computes max safe loan capacity and EMI cap ($\le 35\%$ net income) to prevent default during lean weeks.
  - Pre-qualifies gig partners for top Indian NBFCs (**Tata Capital, Bajaj Finance, Mahindra Finance, Shriram Finance**).

### 3. 🛡️ Three-Tier Fault-Tolerant AI Pipeline
Even if cloud API keys expire or rate limits (HTTP 429) occur, FinBridge never breaks:
1. **Tier 1**: Google Gemini 1.5 Flash (`google-generativeai`).
2. **Tier 2**: OpenRouter cascading across `DeepSeek-V3`, `LLaMA-3.1 8B`, `Gemma-2 9B`, `Qwen-2.5 7B`.
3. **Tier 3**: Domain Knowledge Base with deterministic Indian financial rules & JSON schemas.

---

## 🚀 Instant Recruiter Demo & Sandbox

FinBridge comes pre-loaded with a **One-Click Sandbox** so recruiters and interviewers can test the complete system immediately without external credentials:

1. **Pre-Seeded Demo Account**:
   - **Username**: `demo_worker`
   - **Password**: `password123`
   - **Bearer API Token**: `demo_bearer_token_finbridge_2025`
2. **One-Click Demo Statement**:
   - Navigate to `/bank/connect/` and click **"⚡ Load Demo Statement"** to instantly ingest 6 months of realistic Zomato & Swiggy delivery partner transactions.

---

## 🌐 REST API & OpenAPI Docs

The headless FastAPI REST engine is documented via Swagger UI and ReDoc:

| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :---: |
| `GET` | `/api/health` | System health check and engine version | No |
| `GET` | `/api/demo/sample-data` | Public sandbox analytics for portfolio preview | No |
| `GET` | `/api/insights` | Full financial & volatility analytics payload | **Bearer Token** |
| `GET` | `/api/insights/volatility` | Focused IVI score, runway days, and micro-SIP sizes | **Bearer Token** |
| `POST` | `/api/agents/health` | Query Health & Micro-Insurance AI Agent | **Bearer Token** |
| `POST` | `/api/agents/invest` | Query Investment & SIP AI Agent | **Bearer Token** |
| `POST` | `/api/agents/loan` | Query Loan & NBFC Eligibility AI Agent | **Bearer Token** |

> **Interactive Swagger Docs**: Visit `http://127.0.0.1:8000/api/docs` while the server is running.

---

## 💻 Installation & Setup

### Option 1: Quick Local Setup

```bash
# 1. Clone the repository
git clone https://github.com/your-username/finbridge.git
cd finbridge

# 2. Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables (Optional - defaults work out of the box)
cp .env.example .env

# 5. Run migrations & seed demo dataset
python run_setup.py

# 6. Start the unified ASGI server
uvicorn finapps.asgi:app --host 127.0.0.1 --port 8000 --reload
```

Visit **`http://127.0.0.1:8000`** in your browser.

---

### Option 2: Docker Container Deployment

```bash
# Build and run containerized service
docker-compose up --build
```

---

## 🧪 Automated Testing Suite

FinBridge includes automated test coverage for statement ingestion, financial risk scoring bounds, and FastAPI bearer authentication:

```bash
python run_tests.py
```

```
test_compute_insights_from_dataframe ... ok
test_compute_insights_from_sample_csv ... ok
test_authorized_insights ... ok
test_health ... ok
test_public_demo_sandbox ... ok
test_unauthorized ... ok

----------------------------------------------------------------------
Ran 6 tests in 0.38s (100% OK)
```

---

## 📂 Project Structure

```
├── api/
│   └── app.py                  # FastAPI REST app with Pydantic v2 schemas & auth
├── apps/
│   ├── accounts/               # User authentication, profiles & API token models
│   ├── banking/                # Bank connection, CSV uploads & Supabase client
│   ├── insights/               # ML Engine (Volatility Index, Emergency Runway, Categorization)
│   └── agents/                 # AI Advisory Services (Health, Invest, Loan) & AJAX endpoints
├── finapps/
│   ├── asgi.py                 # Unified Starlette router (FastAPI + Django)
│   ├── settings.py             # App settings & LLM configuration
│   └── templates/ & static/    # Base layouts & landing page
├── samples/
│   └── gig_worker_statement_sample.csv  # 6-month Indian gig delivery transaction dataset
├── tests/                      # Automated unit and API test suites
├── Dockerfile & docker-compose.yml       # Production deployment configs
├── run_setup.py                # One-click database migration & demo seeder
├── run_tests.py                # Automated test runner
└── requirements.txt            # Project dependencies
```

---

## 🌟 Key Placement & Engineering Highlights

- **Dual ASGI Gateway**: Demonstrates production mastery of marrying Django ORM & admin with FastAPI async speed under Starlette.
- **Financial ML Algorithms**: Custom implementation of cash-flow volatility, debt-to-income caps, and compound interest math without black-box lock-in.
- **Fail-Safe Agentic Architecture**: Graceful multi-model fallback ensures 100% uptime during live technical demos and interviews.
- **Empathetic Domain Design**: Solves genuine socio-economic challenges for unorganized informal gig workers in emerging markets.

---

<div align="center">
  <sub>Built with ❤️ for Indian Gig Economy Workers.</sub>
</div>
