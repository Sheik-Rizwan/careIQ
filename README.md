# CareIQ — Intelligent Elderly Care Management Platform

A production-ready, multi-tenant healthcare SaaS platform for elderly care homes.

## 🏗️ Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌──────────────┐
│    Frontend      │────▶│    Backend       │────▶│  PostgreSQL   │
│  React+TS+MUI   │     │  FastAPI+Django  │     │    + RLS      │
│    Port 3000     │     │    Port 8000     │     │   Port 5432   │
└─────────────────┘     └────────┬────────┘     └──────────────┘
                                 │
                    ┌────────────┼────────────┐
                    │            │            │
              ┌─────▼────┐ ┌────▼────┐ ┌─────▼─────┐
              │  Redis    │ │ OpenAI  │ │ Pinecone  │
              │  Cache    │ │ GPT-4o  │ │  Vectors  │
              │ Port 6379 │ │ Whisper │ │           │
              └──────────┘ └─────────┘ └───────────┘
```

## 🚀 Quick Start

### 1. Clone and configure
```bash
cp .env.example .env
# Edit .env with your API keys
```

### 2. Start with Docker
```bash
docker-compose up --build
```

### 3. Run Django migrations
```bash
docker exec careiq-backend python manage.py makemigrations app
docker exec careiq-backend python manage.py migrate
```

### 4. Access
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000/api/docs
- **Health Check**: http://localhost:8000/api/v1/health

## 📋 Features

### For Caregivers
- Resident dashboard with health alerts
- Quick note input (text + voice)
- AI chatbot scoped to current resident
- Full resident profile view (7 tabs)

### For Admins
- Dashboard with live stats
- Multi-tab resident creation with voice input
- Caregiver real-time tracking
- AI assistant (resident + operational queries)
- Audit log viewer
- Backup management
- ML insights (anomaly detection + coverage scoring)

## 🔐 Security
- RS256 JWT authentication
- PostgreSQL Row-Level Security (RLS)
- Per-tenant Fernet encryption
- bcrypt password hashing (12 rounds)
- Redis-based rate limiting (100 req/min)
- Token blacklisting on logout

## 🛠️ Tech Stack
- **Backend**: FastAPI + Django ORM + PostgreSQL + Redis + Celery
- **Frontend**: React 18 + TypeScript + MUI v5 + Zustand + React Query
- **AI**: OpenAI GPT-4o + LangChain + Pinecone + Whisper
- **ML**: scikit-learn IsolationForest
- **Infrastructure**: Docker Compose
