# AquaMind AI 💧

**AI-Powered Water Intelligence & Crop Recommendation Platform for Sustainable Agriculture**

AquaMind AI is an integrated agricultural decision intelligence platform designed to evaluate regional groundwater safety, real-time weather telemetry, soil NPK chemistry, and machine learning crop suitability scores to deliver actionable, government-grade decision support.

---

## 🌟 Key Features

- **Hydro-Geological Aquifer Evaluation**: Analyzes CGWB water table depth observations to classify aquifer safety (`Healthy`, `Moderate`, `Deep`, `Very Deep`).
- **Machine Learning Crop Predictor**: Employs Scikit-Learn Random Forest models to predict optimal crop varieties across 22 crop classes based on soil N-P-K, pH, temperature, humidity, and rainfall parameters.
- **Database-First Weather Telemetry Cache**: Integrates live OpenWeather REST API with a 60-minute database cache TTL for optimal request performance.
- **Gemini 2.5 Flash AI Explanation Reports**: Generates structured, farmer-friendly 10-section explanation reports with a 100% deterministic fallback shield for offline resilience.
- **PDF Report Exporter**: Exports comprehensive agronomic summaries into downloadable PDF documents using ReportLab.
- **Secure Identity & Role-Based Access**: Features OAuth2 password flows, JWT access & refresh tokens, bcrypt password hashing, and user enumeration protection.

---

## 📊 Primary Groundwater Dataset

The platform evaluates hydro-geological health using six-hourly automated telemetry observations:

- **Dataset Name**: Ground Water Level (Telemetry – Six Hourly / Hourly) Dataset (2021–2025)
- **State**: Rajasthan
- **Time Period**: 2021–2025
- **Data Producer**: Central Ground Water Board (CGWB)
- **Portal**: National Water Data Portal (NWDP)
- **Maintained by**: National Water Informatics Centre (NWIC), Ministry of Jal Shakti, Government of India
- **Format**: CSV / API
- **Observations**: Six-hourly telemetry groundwater level measurements from CGWB monitoring stations. Includes timestamps, station metadata, geographic hierarchy, and water table depth ($\text{m bgl}$).

> **Official Citation**: Ground Water Level (Telemetry – Six Hourly / Hourly) Dataset (2021–2025), published on the National Water Data Portal (NWDP) by the Central Ground Water Board (CGWB), Ministry of Jal Shakti, Government of India. The portal is managed by the National Water Informatics Centre (NWIC).

---

## 🛠️ Technology Stack

| Component | Technologies Used |
| :--- | :--- |
| **Frontend UI** | Streamlit 1.32+, ReportLab (PDF Generator), Custom HSL CSS Design System |
| **Backend API** | FastAPI 0.110+, Python 3.12, Uvicorn (ASGI Async Server) |
| **Database & ORM** | PostgreSQL 15, AsyncPG Driver, SQLAlchemy 2.0 Async, Alembic Migrations |
| **Machine Learning** | Scikit-Learn, Pandas, NumPy, Joblib Model Serialization |
| **AI Generation** | Google Gemini API (`google-genai` SDK targeting `gemini-2.5-flash`) |
| **DevOps & Containers**| Docker, Docker Compose, Linux Python 3.12 Slim |

---

## 🏗️ Project Architecture

The application is structured around a **Dual-Container Microservice Architecture**:

```
AquaMind-AI/
├── backend/                  # FastAPI Application Service
│   ├── app/                  # API routes, Services, Repositories, Schemas, Models
│   ├── models/               # Trained Scikit-Learn models (.pkl)
│   ├── Dockerfile            # Backend container configuration
│   └── requirements.txt      # Backend Python dependencies
├── frontend/                 # Streamlit Frontend Service
│   ├── app/                  # Page dispatchers, Components, State, PDF generator
│   ├── Dockerfile            # Frontend container configuration
│   └── requirements.txt      # Frontend Python dependencies
├── datasets/                 # Agricultural NPK & groundwater CSV datasets
├── models/                   # Standardized crop predictor model artifacts
├── notebooks/                # Jupyter notebooks & validation models
├── docker-compose.yml        # Multi-container Docker orchestration
├── ARCHITECTURE.md           # Hydro-geological & caching architecture guide
└── requirements.txt          # Root developer dependency manifest
```

---

## 🚀 Getting Started with Docker (Recommended)

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Aashutosh029/Aqua-mind-ai.git
   cd Aqua-mind-ai
   ```

2. **Launch via Docker Compose:**
   ```bash
   docker compose up --build
   ```

3. **Access Services:**
   - **Frontend Application:** `http://localhost:8501`
   - **Backend API Gateway:** `http://localhost:8000`
   - **Interactive Swagger Documentation:** `http://localhost:8000/docs`
   - **ReDoc API Documentation:** `http://localhost:8000/redoc`

---

## 💻 Local Development Setup

1. **Set up virtual environment:**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   # source .venv/bin/activate  # Linux / macOS
   ```

2. **Install root dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run Services Individually:**
   - **Backend:** `cd backend && uvicorn app.main:app --reload --port 8000`
   - **Frontend:** `cd frontend && streamlit run app/main.py --server.port 8501`

---

## ⚙️ Environment Configuration & Permanent Git Security Policy

AquaMind AI enforces a **Strict Permanent Git Security & Secret Management Policy**. Sensitive credentials (API keys, secrets, database passwords) must **NEVER** be committed to Git repositories.

### 1. Initializing Environment Files
Copy the tracked `.env.example` template files to `.env` in both backend and frontend directories:

```bash
# Initialize Backend Environment Configuration
cp backend/.env.example backend/.env

# Initialize Frontend Environment Configuration
cp frontend/.env.example frontend/.env
```

### 2. Environment Variable Reference

| Parameter | Required? | Location | Description |
| :--- | :---: | :--- | :--- |
| `SECRET_KEY` | **Yes** | `backend/.env` | Secret key for cryptographic operations |
| `JWT_SECRET_KEY` | **Yes** | `backend/.env` | Secret key for signing OAuth2 access tokens |
| `JWT_REFRESH_SECRET` | **Yes** | `backend/.env` | Secret key for signing refresh tokens |
| `DATABASE_URL` | **Yes** | `backend/.env` | PostgreSQL AsyncPG database URL |
| `OPENWEATHER_API_KEY` | **Yes** | `backend/.env` | Upstream OpenWeather API key |
| `GEMINI_API_KEY` | **Yes** | `backend/.env` | Google Gemini AI API key |
| `BACKEND_API_URL` | **Yes** | `frontend/.env` | Backend API gateway URL (`http://localhost:8000/api/v1`) |

### 3. Security Best Practices & Secret Protection
- **Never Commit Secrets**: Real `.env` files are ignored by `.gitignore` and must **never** be tracked by Git.
- **Always Track `.env.example`**: Update `.env.example` whenever new configuration parameters are added so other developers have a valid template.
- **Startup Validation**: The backend automatically validates environment variables at startup and halts cleanly if required keys are missing.
- **Rotating Compromised Keys**: If an API key is exposed:
  1. Revoke the key immediately at the provider (OpenWeather / Google AI Studio).
  2. Generate a new key and update `backend/.env`.
  3. Restart backend services: `docker compose restart backend`.
  4. If committed to Git history, purge historical occurrences using `git-filter-repo`:
     ```bash
     pip install git-filter-repo
     git filter-repo --replace-text scratch/git_replacements.txt --force
     ```

---

## 🤝 Contributing

We welcome open-source contributions! Please read our [CONTRIBUTING.md](CONTRIBUTING.md) guide for details on branch conventions, coding standards, and pull request workflows.

---

## 📄 License & Release
Released under the [Apache 2.0 License](LICENSE).  
Current Version: `v1.0.0`

