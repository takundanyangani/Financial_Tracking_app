# 💰 FinTrack ZW
### Data-Driven Financial Tracking and Decision Support System for Zimbabwe

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Flask](https://img.shields.io/badge/Flask-3.0-lightgrey)
![SQLite](https://img.shields.io/badge/Database-SQLite%2FMySQL-green)
![License](https://img.shields.io/badge/License-MIT-yellow)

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
| 💼 Business Module | Track sales, expenses, and net profit |
| 💳 Personal Module | Track income, spending categories, and savings |
| 🔗 Cross-Analysis | Compare business profit vs personal spending |
| 💡 Smart Insights | Automated financial warnings and tips |
| 🏥 Health Score | 0–100 financial health rating |
| 📊 Charts | Doughnut and bar charts for visual analysis |
| 📱 Mobile-Friendly | Responsive design works on phones |
| 🌙 Dark Theme | Easy on the eyes, day or night |

---

## 🧩 Tracking Modes

Choose how you want to use FinTrack at registration (changeable in Settings):

- **Business Only** — Sales, expenses, profit tracking
- **Personal Only** — Income, spending categories, savings rate
- **Both (Recommended)** — Full system + cross-analysis insights

---

## ⚙️ Tech Stack

- **Backend:** Python 3.10+ / Flask 3.0
- **Database:** SQLite (development) / MySQL (production)
- **ORM:** Flask-SQLAlchemy
- **Auth:** Flask-Login + Werkzeug password hashing
- **Migrations:** Flask-Migrate (Alembic)
- **Frontend:** Jinja2 HTML templates, vanilla CSS + JS
- **Charts:** Chart.js 4.4
- **Fonts:** Outfit (Google Fonts)
- **Future:** Electron (desktop), Capacitor (mobile)

---

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/fintrack-zw.git
cd fintrack-zw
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
cp .env.example .env
# Edit .env and set your SECRET_KEY
```

### 5. Run the Application
```bash
python run.py
```

Visit: **http://localhost:5000**

---

## 📁 Project Structure

```
fintrack-zw/
├── app/
│   ├── __init__.py          # App factory
│   ├── config.py            # Configuration
│   ├── models/
│   │   ├── user.py          # User accounts
│   │   ├── business.py      # Business records
│   │   └── personal.py      # Personal records
│   ├── routes/
│   │   ├── auth.py          # Login, register, settings
│   │   ├── business.py      # Business CRUD
│   │   ├── personal.py      # Personal CRUD
│   │   ├── analytics.py     # Dashboard & reports
│   │   ├── help.py          # Help page
│   │   └── errors.py        # 404 / 500 handlers
│   ├── services/
│   │   └── analytics_engine.py  # Calculations & insights
│   ├── static/
│   │   ├── css/             # Stylesheets
│   │   └── js/              # Scripts
│   └── templates/
│       ├── base.html        # Master layout
│       ├── auth/            # Login, register, settings
│       ├── dashboard/       # All dashboard pages
│       ├── help/            # Help & guide
│       └── errors/          # 404, 500 pages
├── instance/                # SQLite database (auto-created)
├── migrations/              # Database migrations
├── tests/                   # Unit tests
├── docs/                    # Documentation
├── .env                     # Environment variables
├── .env.example             # Template for .env
├── .gitignore
├── requirements.txt
├── run.py                   # Entry point
└── README.md
```

---

## 🗄️ Database Models

### User
| Field | Type | Description |
|---|---|---|
| id | Integer | Primary key |
| username | String | Display name |
| email | String | Login email |
| password_hash | String | Hashed password |
| mode | String | 'business', 'personal', 'both' |
| currency | String | 'USD', 'ZWG', 'ZAR' |

### BusinessRecord
| Field | Type | Description |
|---|---|---|
| id | Integer | Primary key |
| user_id | FK | Owner |
| record_type | String | 'sale' or 'expense' |
| category | String | e.g. 'stock', 'transport' |
| amount | Float | Transaction amount |
| description | String | Optional notes |
| date | Date | Transaction date |

### PersonalRecord
| Field | Type | Description |
|---|---|---|
| id | Integer | Primary key |
| user_id | FK | Owner |
| record_type | String | 'income' or 'expense' |
| category | String | e.g. 'food', 'transport' |
| amount | Float | Transaction amount |
| description | String | Optional notes |
| date | Date | Transaction date |

---

## 🔮 Future Roadmap

- [ ] Desktop app via Electron
- [ ] Mobile app via Capacitor (Android/iOS)
- [ ] PDF report export
- [ ] Multi-currency conversion
- [ ] Machine learning spending predictions
- [ ] EcoCash / Mukuru integration
- [ ] Offline-first PWA support
- [ ] Multi-language (Shona, Ndebele)

---

## 🧪 Running Tests

```bash
pytest tests/ -v
```

---

## 🤝 Contributing

This is an academic project developed at Midlands State University, Zimbabwe.
Pull requests are welcome for improvements and bug fixes.

---

## 📄 License

MIT License — free to use, modify, and distribute.

---

*Built with ❤️ for Zimbabwe's informal economy*
