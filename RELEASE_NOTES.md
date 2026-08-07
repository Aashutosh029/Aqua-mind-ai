# AquaMind AI v1.0.0 — Rajasthan Agricultural Decision Support System

## 🚀 Release Overview

**AquaMind AI v1.0.0** is the initial major open-source release of the **Rajasthan Agricultural Decision Support System (RDSS)**. Designed specifically for Rajasthan's hyper-arid and semi-arid agro-climatic zones, AquaMind AI bridges machine learning crop prediction with scientifically grounded hydrogeological risk assessment, real-time weather telemetry, and generative AI agronomic advisory.

---

## 🌟 Key Capabilities

### 1. Rajasthan Decision Support Engine (RDSE)
- **Post-Inference Decision Layer**: Converts 22 ML crop probability candidates into actionable agronomic recommendations.
- **Multi-Factorial Scoring Engine**: Evaluates crops across 6 domain criteria:
  - Regional Suitability ($25\%$)
  - Seasonal Fit ($20\%$)
  - Groundwater Safety ($20\%$)
  - Weather Alignment ($15\%$)
  - Soil Compatibility ($10\%$)
  - Machine Learning Confidence ($10\%$)

### 2. CGWB / NRSC Standard GIS Groundwater Map
- **Dual Map Visualization Modes**:
  - `Depth View (mbgl)`: Continuous hydrogeological depth color scale ($0\text{m}$ dark blue to $>40\text{m}$ dark red).
  - `RDSE Risk View`: 7-level risk classification (Healthy 🔵, Safe 🟢, Moderate 🟡, Semi-Critical 🟠, Critical 🔴, Over-Exploited 🟥, Extreme Stress 🟣).
- **Interactive Leaflet Cartography**: Light GIS basemap (`CartoDB Positron`), crisp white district outlines, gold active selection border, floating title header, and bottom-right legend.

### 3. AI-Powered Agricultural Advisory
- **Google Gemini AI Integration**: Generates structured, natural-language agronomic explanation reports translating decision vectors into actionable farming guidance.
- **Offline Resilience Shield**: 100% deterministic fallback generator ensuring uninterrupted advice even during upstream API outages.
- **PDF Report Exporter**: Downloadable summary reports generated via `reportlab`.

### 4. Enterprise Architecture & Microservices
- **FastAPI Async Backend**: High-performance REST API gateway (`http://localhost:8000`) with interactive Swagger (`/docs`) and OpenAPI schema (`/openapi.json`).
- **Streamlit Interactive UI**: Responsive guided wizard (`http://localhost:8501`), rank-indexed crop cards (`#1` to `#5`), water demand badges, and side-by-side top 5 comparison matrix.
- **PostgreSQL Database**: AsyncPG driver and Alembic database migrations.
- **Docker Compose Orchestration**: Single-command container deployment (`docker compose up --build`).

---

## 📦 What's Included

- **Backend Microservice**: `backend/` (FastAPI, Alembic, PostgreSQL, XGBoost models)
- **Frontend Microservice**: `frontend/` (Streamlit, Folium GIS map, ReportLab PDF exporter)
- **Production ML Binaries**: Pre-trained crop prediction and groundwater stress model artifacts in `backend/models/`
- **Documentation & Architecture**: `docs/ARCHITECTURE.md`, `README.md`, `CHANGELOG.md`, `CITATION.cff`
- **Community Templates**: `LICENSE` (Apache 2.0), `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `SECURITY.md`, `.github/` workflows & issue templates

---

## 🚀 Quick Start with Docker

```bash
# 1. Clone the repository
git clone https://github.com/Aashutosh029/Aqua-mind-ai.git
cd Aqua-mind-ai

# 2. Launch containerized services
docker compose up --build
```

Access the application:
- **Streamlit UI**: `http://localhost:8501`
- **Backend API Gateway**: `http://localhost:8000`
- **Swagger Documentation**: `http://localhost:8000/docs`
