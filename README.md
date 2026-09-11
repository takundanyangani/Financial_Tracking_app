# 💰 FinTrack ZW
### Data-Driven Financial Tracking and Decision Support System for Zimbabwe

![Python](https://img.shields.io/badge/Python-3.12+-blue)
![Flask](https://img.shields.io/badge/Flask-3.1-lightgrey)
![SQLite](https://img.shields.io/badge/Database-SQLite%2FMySQL-green)
![License](https://img.shields.io/badge/License-MIT-yellow)
[![tests](https://github.com/takundanyangani/Financial_Tracking_app/actions/workflows/tests.yml/badge.svg)](https://github.com/takundanyangani/Financial_Tracking_app/actions/workflows/tests.yml)

---

## 📌 Overview

FinTrack ZW is a simple, accessible, and intelligent financial tracking system
designed specifically for **informal businesses and individuals in Zimbabwe**.
It bridges the gap between business performance and personal financial behaviour
using a built-in cross-analysis engine.

---

## ✨ Features

| Feature | Description |
|---|---|
| 💼 Business Module | Track sales and expenses by category, and net profit for any period |
| 💳 Personal Module | Track income, spending categories, and savings rate |
| 🔗 Cross-Analysis | Compare business profit with personal spending |
| 💡 Smart Insights | Automatic warnings and tips in plain language |
| 🏥 Health Score | 0–100 financial health rating |
| 🎯 Goals | Savings, revenue, profit and spending-limit targets that update from your records |
| 🤖 AI Predictions | Revenue/profit forecasts (linear regression), spending trend, unusual-transaction alerts |
| 📄 PDF Reports | Download a formatted report for any period |
| 📰 News Feed | Business news for your country, city and industry (NewsAPI key required) |
| 📊 Charts | Doughnut, bar and trend charts (Chart.js) |
| 📱 Mobile-Friendly | Responsive layout with a collapsible sidebar |
| 🌙 Themes | Dark, light, or follow your device setting |

---

## 🧩 Tracking Modes

Choose how you want to use FinTrack at registration (changeable in Settings):

- **Business Only** — Sales, expenses, profit tracking
- **Personal Only** — Income, spending categories, savings rate
- **Both (Recommended)** — Full system + cross-analysis insights

---

## ⚙️ Tech Stack

- **Backend:** Python 3.12+ / Flask 3.1
- **Database:** SQLite (development) / MySQL or PostgreSQL (production)
- **ORM:** Flask-SQLAlchemy, with Flask-Migrate (Alembic) for schema changes
- **Auth & security:** Flask-Login, Werkzeug password hashing, Flask-WTF CSRF protection
- **Analytics:** NumPy and scikit-learn; PDF reports with ReportLab
- **Frontend:** Jinja2 templates, vanilla CSS and JavaScript
- **Charts:** Chart.js 4.4 (loaded only on pages that show a chart, with a Subresource Integrity hash)
- **Fonts:** Outfit (Google Fonts)

---

## 🛡️ Security

- Every record query is filtered by the signed-in user; other people's records return 404
- CSRF protection on every form; sign-out and all changes use `POST`
- Server-side validation of amounts, dates, categories and settings (`app/validation.py`)
- Sign-in rate limiting, safe post-login redirects and sessions reset at sign-in
- Nonce-based Content-Security-Policy plus `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`, and HSTS over HTTPS
- No secrets in the repository; the app refuses to start in production without `SECRET_KEY`

---

## 🚀 Quick Start

**Requirements:** Python 3.12 or newer.

### 1. Clone the Repository
```bash
git clone https://github.com/takundanyangani/Financial_Tracking_app.git
cd Financial_Tracking_app
```

### 2. Create a Virtual Environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment
```bash
cp .env.example .env        # Windows: copy .env.example .env
# Optional for local use: set SECRET_KEY (otherwise a temporary key is used) and NEWS_API_KEY
```

### 5. Run the Application
```bash
python run.py
```

Visit: **http://localhost:5000**. The SQLite database is created automatically in the `instance/` folder.

---

## 🔧 Configuration

| Variable | Default | Purpose |
|---|---|---|
| `SECRET_KEY` | — | **Required in production.** Long random string that signs sessions |
| `SITE_URL` | *(browser address)* | Public origin, e.g. `https://fintrack.example.com`, used for canonical links, sitemap and share previews |
| `DATABASE_URL` | `sqlite:///fintrack.db` | SQLAlchemy database URL |
| `NEWS_API_KEY` | — | Enables the News Feed |
| `TRUST_PROXY` | `0` | `1` behind a proxy/load balancer |
| `SESSION_COOKIE_SECURE` | on if `SITE_URL` is `https://` | Cookies over HTTPS only |
| `FLASK_CONFIG` | `production` (`development` for `run.py`) | Which config class `create_app()` uses |

---

## 🌐 Deploying with a Custom Domain

1. Deploy to a Python host (for example Render, Railway or a Linux VPS) and start the app with a production server:
   `gunicorn "app:create_app()"` (on Windows: `waitress-serve --call app:create_app`). Install that server separately; it isn't in `requirements.txt`.
2. Set `SECRET_KEY`, `SITE_URL=https://your-domain`, `TRUST_PROXY=1`, and a persistent `DATABASE_URL`.
3. Add the `CNAME` (or `A`) record your host gives you in your domain's DNS settings, and turn on HTTPS.
4. Submit `https://your-domain/sitemap.xml` in Google Search Console.

---

## 🔎 Search, Sharing and AI Crawlers

- Public landing page, sign-in, registration and help guide with unique titles, meta descriptions, one `<h1>` each, and canonical links
- `robots.txt`, `sitemap.xml` and `llms.txt`; private pages send `noindex`
- Open Graph and Twitter card tags with a 1200×630 share image
- JSON-LD structured data (`WebSite`, `WebApplication`, `Person`, `BreadcrumbList`) and visible breadcrumbs
- Favicon (`.ico` + `.svg`), Apple touch icon and web app manifest
- Custom 400/403/404/405/429/500 error pages

---

## 📁 Project Structure

```
Financial_Tracking_app/
├── app/
│   ├── __init__.py          # App factory
│   ├── config.py            # Configuration classes
│   ├── security.py          # Rate limiting, safe redirects, CSP nonce, headers
│   ├── seo.py               # Canonical URLs and structured data
│   ├── validation.py        # Form validation helpers
│   ├── models/              # User, BusinessRecord, PersonalRecord, Goal
│   ├── routes/              # auth, business, personal, analytics, goals, news, help,
│   │                        # public (landing), crawlers (robots/sitemap/llms), errors
│   ├── services/            # analytics_engine, ml_engine, pdf_service, news_service
│   ├── static/              # css/, js/, icons, share image, web manifest
│   └── templates/           # base.html (app), public_base.html (public), pages
├── docs/                    # Project documentation
├── tests/                   # pytest suite
├── .env.example             # Settings template (copy to .env)
├── requirements.txt         # Runtime dependencies (pinned)
├── requirements-dev.txt     # Test dependencies
└── run.py                   # Local development entry point
```

---

## 🗄️ Database Models

### User
| Field | Type | Description |
|---|---|---|
| id | Integer | Primary key |
| username | String | Display name (unique) |
| email | String | Login email (unique) |
| password_hash | String | Hashed password |
| mode | String | 'business', 'personal', 'both' |
| currency | String | 'USD', 'ZWG', 'ZAR' |
| theme | String | 'dark', 'light', 'system' |

### BusinessRecord / PersonalRecord
| Field | Type | Description |
|---|---|---|
| id | Integer | Primary key |
| user_id | FK | Owner |
| record_type | String | 'sale' or 'expense' / 'income' or 'expense' |
| category | String | e.g. 'Rent', 'Food & Groceries' |
| amount | Numeric(12, 2) | Transaction amount |
| description | String | Optional notes |
| date | Date | Transaction date |

### Goal
| Field | Type | Description |
|---|---|---|
| category | String | 'savings', 'revenue', 'expense_limit', 'profit' |
| target_amount / current_amount | Numeric(12, 2) | Target and synced progress |
| deadline | Date | Optional |
| status | String | 'active', 'achieved', 'failed' |

---

## 🧪 Running Tests

```bash
pip install -r requirements-dev.txt
pytest
```

---

## 🔮 Future Roadmap

- [ ] Desktop app via Electron
- [ ] Mobile app via Capacitor (Android/iOS)
- [ ] Multi-currency conversion
- [ ] EcoCash / Mukuru integration
- [ ] Offline-first PWA support
- [ ] Multi-language (Shona, Ndebele)

---

## 🤝 Contributing

This is an academic project developed at Midlands State University, Zimbabwe.
Pull requests are welcome for improvements and bug fixes.

---

## 📄 License

[MIT](LICENSE) © Takunda Nyangani

---

*Built with ❤️ for Zimbabwe's informal economy*
