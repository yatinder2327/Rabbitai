# 📊 Sales Insight Automator

> **Rabbitt AI** — AI Cloud DevOps Engineer Assessment  
> Built by: [Your Name] | Role: AI Cloud DevOps Engineer

A secure, containerized full-stack application that ingests sales data (CSV/XLSX), generates an executive narrative using an LLM (Google Gemini / Groq), and delivers it directly to a recipient's inbox.

---

## 🔗 Live Deployments

| Service | URL |
|---|---|
| **Frontend** | `https://sales-insight-automator.vercel.app` |
| **Backend API** | `https://sales-insight-api.onrender.com` |
| **Swagger Docs** | `https://sales-insight-api.onrender.com/docs` |
| **ReDoc** | `https://sales-insight-api.onrender.com/redoc` |
| **Health Check** | `https://sales-insight-api.onrender.com/health` |

---

## ⚡ Quick Start (Docker)

### Prerequisites
- Docker & Docker Compose installed
- API keys (see `.env.example`)

### 1. Clone & configure

```bash
git clone https://github.com/yourusername/sales-insight-automator.git
cd sales-insight-automator

# Copy and fill in your environment variables
cp .env.example .env
nano .env
```

### 2. Spin up the stack

```bash
docker compose up --build
```

This starts:
- **Frontend** → http://localhost:3000
- **Backend API** → http://localhost:8000
- **Swagger UI** → http://localhost:8000/docs

### 3. Stop the stack

```bash
docker compose down
```

---

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                        User Browser                         │
│          React SPA (Vite) · Drag & Drop Upload              │
└────────────────────────┬────────────────────────────────────┘
                         │ POST /api/v1/analyze
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI Backend                           │
│  ┌──────────────┐  ┌──────────────┐  ┌─────────────────┐   │
│  │ File Parser  │→ │  AI Engine   │→ │  Email Service  │   │
│  │ (pandas)     │  │ Gemini/Groq  │  │  (SMTP/TLS)     │   │
│  └──────────────┘  └──────────────┘  └─────────────────┘   │
│           Rate Limiting · CORS · Input Validation            │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔒 Security Implementation

### 1. Rate Limiting
Using `slowapi` (SlowAPI) to limit requests to **10 per minute per IP** on the `/analyze` endpoint. Exceeding this returns HTTP 429 with a `Retry-After` header.

```python
@limiter.limit("10/minute")
async def analyze_sales(request: Request, ...):
```

### 2. Input Validation
- **File type whitelist**: Only `.csv`, `.xlsx`, `.xls` accepted (checked by extension AND content validation via pandas)
- **File size cap**: 10MB maximum — enforced before any processing begins
- **Row limit**: Maximum 10,000 rows to prevent DoS via oversized files
- **Email format**: Regex validated before any downstream call

### 3. CORS Policy
Configured with an explicit `allow_origins` list — only the deployed frontend domain is permitted. Wildcard `*` is never used in production.

### 4. No Secrets in Code
All credentials (API keys, SMTP passwords) are injected via environment variables. `.env` is gitignored. A `.env.example` is provided for reference.

### 5. Non-root Docker Container
The backend runs as a dedicated `appuser` (non-root) inside the container, reducing the blast radius of any container escape.

### 6. TLS for Email
SMTP connections use `STARTTLS` on port 587 — credentials and email content are never sent in plaintext.

---

## 🧪 Testing the API (Swagger)

Navigate to `/docs` on the backend URL. You can:
1. Use the `POST /api/v1/analyze` endpoint
2. Upload the provided `sales_q1_2026.csv`
3. Enter a recipient email
4. Execute and see the response inline

---

## 📁 Project Structure

```
sales-insight-automator/
├── frontend/                  # React + Vite SPA
│   ├── src/
│   │   ├── App.jsx            # Main application component
│   │   └── App.css            # Distinctive dark industrial styling
│   ├── Dockerfile             # Multi-stage nginx build
│   └── vercel.json            # Vercel deployment config
│
├── backend/                   # FastAPI Python API
│   ├── app/
│   │   ├── main.py            # App entrypoint + middleware
│   │   ├── api/routes.py      # Endpoint definitions
│   │   ├── core/config.py     # Pydantic settings (env-driven)
│   │   ├── services/
│   │   │   ├── file_parser.py # CSV/XLSX parsing with pandas
│   │   │   ├── ai_engine.py   # Gemini + Groq integration
│   │   │   └── email_service.py # SMTP email delivery
│   │   └── models/schemas.py  # Pydantic request/response models
│   ├── requirements.txt
│   └── Dockerfile             # Multi-stage Python build
│
├── .github/
│   └── workflows/ci.yml       # GitHub Actions CI pipeline
├── docker-compose.yml         # Full stack orchestration
├── render.yaml                # Render backend deployment
├── .env.example               # Config template
└── README.md                  # This file
```

---

## 🤖 AI Engine

The AI engine supports two providers with automatic fallback:

| Provider | Model | Priority |
|---|---|---|
| Google Gemini | `gemini-1.5-flash` | Primary (if `AI_PROVIDER=gemini`) |
| Groq | `llama3-70b-8192` | Fallback |
| Template | Structured summary | Final fallback (no API key needed) |

The prompt instructs the LLM to produce a structured executive report with: overview, KPIs, regional breakdown, operational notes, recommendations, and risk flags.

---

## 🔄 CI/CD Pipeline

GitHub Actions runs on every **Pull Request to `main`**:

1. **Backend CI** — Ruff linting + import validation + pytest
2. **Frontend CI** — `npm ci` + `npm run build` verification  
3. **Docker Validation** — Both Dockerfiles built and verified
4. **Security Scan** — Trivy filesystem vulnerability scan (CRITICAL/HIGH)

---

## 📧 Email Configuration

Using Gmail with App Passwords (recommended for quick setup):
1. Enable 2FA on your Google account
2. Go to `myaccount.google.com → Security → App Passwords`
3. Generate a password for "Mail"
4. Set `SMTP_USERNAME=your@gmail.com` and `SMTP_PASSWORD=<app-password>`

For production, use **SendGrid**, **Resend**, or **AWS SES** SMTP instead.

---

## 📊 Reference Data

`sales_q1_2026.csv` (included for testing):

```csv
Date,Product_Category,Region,Units_Sold,Unit_Price,Revenue,Status
2026-01-05,Electronics,North,150,1200,180000,Shipped
2026-01-12,Home Appliances,South,45,450,20250,Shipped
2026-01-20,Electronics,East,80,1100,88000,Delivered
2026-02-15,Electronics,North,210,1250,262500,Delivered
2026-02-28,Home Appliances,North,60,400,24000,Cancelled
2026-03-10,Electronics,West,95,1150,109250,Shipped
```

**Expected output**: Total Revenue $663,750 | Electronics dominant | North region top performer.
