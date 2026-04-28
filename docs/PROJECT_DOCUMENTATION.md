# FinTrack ZW — Project Documentation
## Data-Driven Financial Tracking and Decision Support System

**Version:** 1.0.0
**Author:** [Your Name]
**Institution:** Midlands State University, Zimbabwe
**Department:** Faculty of Information Science and Technology

---

## 1. Introduction

### 1.1 Background
Zimbabwe's informal economy accounts for a significant portion of economic activity,
with millions of traders, vendors, and small business operators conducting transactions
daily without formal financial record-keeping tools. Existing systems are either too
complex, too expensive, or require constant internet connectivity — making them
inaccessible to the average informal trader.

### 1.2 Problem Statement
Informal businesses and individuals in Zimbabwe lack simple, affordable, and
data-driven financial tracking tools tailored to their context. This leads to poor
financial discipline, inability to measure business performance, and no separation
between business and personal finances.

### 1.3 Objectives

**Main Objective:**
To develop a simple, accessible, and intelligent financial tracking and decision
support system for informal businesses and individuals in Zimbabwe.

**Specific Objectives:**
1. To capture and store business transactions (sales, expenses, profit calculations)
2. To track personal income and categorized spending
3. To generate automated data-driven insights from financial patterns
4. To support cross-analysis between business and personal finances
5. To provide a mobile-friendly, low-bandwidth interface

---

## 2. System Architecture

### 2.1 Technology Stack
| Layer | Technology | Rationale |
|---|---|---|
| Backend | Python / Flask | Lightweight, widely supported, easy to deploy |
| Database | SQLite (dev) / MySQL (prod) | SQLite requires no server setup for development |
| ORM | Flask-SQLAlchemy | Clean database abstraction, migration support |
| Auth | Flask-Login + Werkzeug | Industry-standard secure password hashing |
| Frontend | Jinja2 + HTML/CSS/JS | Server-rendered, works without heavy frameworks |
| Charts | Chart.js | Client-side charts without backend dependencies |

### 2.2 Modular Architecture
The system is divided into four core modules:

```
┌─────────────────────────────────────────────────┐
│                   FinTrack ZW                    │
├─────────────┬──────────────────┬────────────────┤
│  User Module│  Business Module │ Personal Module│
│  (Auth +    │  (Sales,        │ (Income,       │
│   Settings) │   Expenses,     │  Spending,     │
│             │   Profit)       │  Savings)      │
├─────────────┴──────────────────┴────────────────┤
│              Analytics Engine                    │
│  (Summaries, Cross-Analysis, Insights, Scores)  │
└─────────────────────────────────────────────────┘
```

### 2.3 Database Schema (ERD Summary)

```
users (1) ────< business_records (N)
users (1) ────< personal_records (N)
```

---

## 3. Key Features

### 3.1 Mode Selection
The most significant design decision is the user mode system:
- **Business Mode:** Only business tracking features shown
- **Personal Mode:** Only personal finance features shown
- **Both Mode:** Full system with cross-analysis (recommended)

This allows the system to serve different user types without overwhelming
any single type with irrelevant features.

### 3.2 Cross-Analysis Engine
The core innovation of FinTrack ZW. When in "Both" mode, the system:
- Compares business profit against personal spending
- Calculates savings rate from combined data
- Identifies financial inefficiencies through rule-based logic
- Generates human-readable insight messages
- Calculates a 0–100 Financial Health Score

### 3.3 Insight Generation Rules
| Condition | Insight Type | Message |
|---|---|---|
| Personal spending > Business profit | Danger | Urgent overspending warning |
| Profit > 0 but savings <= 0 | Warning | Not saving despite profitability |
| Savings rate < 10% | Warning | Below minimum savings threshold |
| Savings rate >= 20% | Success | Healthy savings rate achieved |
| Spending <= 60% of profit | Success | Strong financial discipline |

### 3.4 Financial Health Score
Calculated on a 0–100 scale:
- Business profitable: +15 points
- Savings positive: +15 points
- Savings rate ≥ 20%: +20 points (≥10%: +10 points)
- Spending ≤ 80% of profit: +10 points
- Base score: 50

---

## 4. User Interface Design

### 4.1 Design Philosophy
- **Dark theme** — reduces eye strain, modern aesthetic
- **Sidebar navigation** — persistent, collapsible on mobile
- **Card-based layout** — scannable, logical grouping
- **Color coding** — green (positive), red (negative), gold (neutral/brand)
- **Monospace numbers** — financial figures are easier to compare

### 4.2 Accessibility
- Keyboard navigable
- Color is never the only indicator (badges + labels used together)
- Mobile responsive with collapsible sidebar
- Works on low-bandwidth connections (minimal external dependencies)

---

## 5. Security

- Passwords hashed using Werkzeug's `generate_password_hash` (PBKDF2-SHA256)
- Session management via Flask-Login
- User data isolation — all queries filtered by `user_id`
- Environment variables used for sensitive config (SECRET_KEY, DATABASE_URL)
- `.gitignore` excludes `.env` and database files

---

## 6. Deployment Guide

### Development
```bash
python run.py
# Runs at http://localhost:5000
```

### Production (Linux + Gunicorn + Nginx)
```bash
pip install gunicorn
gunicorn -w 4 "app:create_app()" -b 0.0.0.0:8000
# Configure Nginx to proxy to port 8000
```

### Database Migration (when models change)
```bash
flask db init        # First time only
flask db migrate -m "Description of change"
flask db upgrade
```

---

## 7. Future Development

### Phase 2 (Desktop App)
Using **Electron.js** to wrap the Flask app into a desktop application:
```bash
npm install -g electron
# Package Flask app into Electron shell
```

### Phase 3 (Mobile App)
Using **Capacitor** to create Android/iOS apps:
```bash
npm install @capacitor/core @capacitor/android
npx cap add android
npx cap build android
```

### Phase 4 (Machine Learning)
- Spending pattern prediction
- Anomaly detection for unusual transactions
- Revenue forecasting using historical trends

---

## 8. Academic Contributions

This project contributes to the following research areas:
1. **Decision Support Systems** — Automated insight generation for non-expert users
2. **Financial Informatics** — Digital tools for financial literacy in developing economies
3. **Human-Centred Design** — Interface design for low-digital-literacy users
4. **Informal Economy Technology** — ICT solutions tailored for the informal sector

---

*FinTrack ZW — Empowering Zimbabwe's Informal Economy Through Data*
