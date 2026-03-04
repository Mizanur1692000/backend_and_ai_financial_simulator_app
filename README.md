# Auth Backend + Financial Simulator API

A Django REST Framework backend with **JWT authentication**, **OTP email verification**, and an **AI-powered financial simulation engine** (Gemini).

---

## Features

### Authentication
- Email-based registration with 6-digit OTP verification
- JWT access + refresh tokens (SimpleJWT)
- Token rotation and blacklisting on logout
- Password reset via OTP

### Financial Profile
- Per-user financial profile stored in PostgreSQL
- Income, expenses, savings, dependents, risk tolerance, and more
- PATCH updates for partial profile changes

### AI Financial Simulator
- Deterministic financial calculations (risk level, disposable income, emergency buffer, etc.)
- AI-generated guidance via Google Gemini (LangChain)
- Personalized analysis based on authenticated user's saved profile
- What-if overrides: pass fields in the request body to test scenarios without modifying the DB

---

## Tech Stack

- Python 3.12+
- Django 5.x
- Django REST Framework
- SimpleJWT (authentication)
- PostgreSQL
- LangChain + Google Generative AI (Gemini)

---

## Setup

### 1. Clone and enter the project

```bash
cd Backend
```

### 2. Create a virtual environment

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the `Backend/` directory:

```env
SECRET_KEY=your-django-secret-key
DEBUG=True

# PostgreSQL
DB_NAME=your_db_name
DB_USER=your_db_user
DB_PASSWORD=your_db_password
DB_HOST=localhost
DB_PORT=5432

# Gemini AI (optional — simulator works without it but returns empty guidance)
GEMINI_API_KEY=your-gemini-api-key

# Email (only needed in production; dev uses console backend)
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
DEFAULT_FROM_EMAIL=noreply@yourapp.com
```

### 5. Run migrations

```bash
python manage.py migrate
```

### 6. Create a superuser (optional)

```bash
python manage.py createsuperuser
```

### 7. Start the server

```bash
python manage.py runserver
```

---

## API Endpoints

### Auth (`/api/auth/`)

| Method | Endpoint              | Auth | Description                        |
|--------|-----------------------|------|------------------------------------|
| POST   | `/register/`          | No   | Create account + send OTP          |
| POST   | `/verify-otp/`        | No   | Verify OTP + activate + get tokens |
| POST   | `/resend-otp/`        | No   | Resend OTP                         |
| POST   | `/login/`             | No   | Login with email + password        |
| POST   | `/refresh/`           | No   | Rotate tokens                      |
| POST   | `/logout/`            | Yes  | Blacklist refresh token             |
| POST   | `/forgot-password/`   | No   | Send password reset OTP            |
| POST   | `/reset-password/`    | No   | Reset password with OTP            |
| GET    | `/me/`                | Yes  | Get user profile                   |
| PATCH  | `/me/`                | Yes  | Update username                    |
| GET    | `/financial-profile/` | Yes  | Get financial profile              |
| PATCH  | `/financial-profile/` | Yes  | Update financial profile           |

### Financial Simulator (`/api/`)

| Method | Endpoint     | Auth | Description                                   |
|--------|--------------|------|-----------------------------------------------|
| POST   | `/simulate/` | Yes  | Run AI simulation from saved profile (+ optional overrides) |

---

## Typical Workflow

```
1. POST /api/auth/register/           → create account, receive OTP via email
2. POST /api/auth/verify-otp/         → activate account, receive JWT tokens
3. PATCH /api/auth/financial-profile/  → save your financial data
4. POST /api/simulate/                 → get AI-powered financial analysis
```

---

## Postman Collection

Import `postman_collection.json` into Postman. The collection auto-saves tokens to variables so requests flow seamlessly in order.

---

## Project Structure

```
Backend/
├── manage.py
├── requirements.txt
├── postman_collection.json
├── .env
├── .gitignore
├── auth_backend/          # Django project settings
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── accounts/              # Auth app
│   ├── models.py          # User, OTPVerification, FinancialProfile
│   ├── serializers.py
│   ├── views.py
│   ├── urls.py
│   ├── admin.py
│   └── utils.py
└── simulator/             # Financial simulation app
    ├── views.py           # Authenticated simulation endpoint
    ├── serializers.py
    ├── urls.py
    └── services/
        ├── calculator.py  # Deterministic financial calculations
        └── ai_engine.py   # Gemini AI guidance generation
```
