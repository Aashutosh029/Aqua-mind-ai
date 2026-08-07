# AquaMind AI — Master System Architecture Blueprint 💧

> **Version**: 1.0.0  
> **Status**: Active / Production Blueprint  
> **Last Updated**: July 2026  
> **Author**: AquaMind AI Engineering Team  

---

## 1. Executive Summary & Project Vision

**AquaMind AI** is an end-to-end agricultural decision intelligence platform designed to address the cascading crises of groundwater depletion, climate volatility, and soil nutrient degradation in modern agriculture.

### 1.1 Core Mission
To empower farmers, agronomists, and government policymakers with real-time, data-driven intelligence that synthesizes regional hydro-geology, soil chemistry, weather telemetry, and machine learning to maximize crop yield while preserving regional water tables.

### 1.2 Key Architectural Pillars
1. **Hydro-Geological Precision**: Categorizes regional aquifer health using the **Ground Water Level (Telemetry – Six Hourly / Hourly) Dataset (2021–2025)** published on the **National Water Data Portal (NWDP)** by the Central Ground Water Board (CGWB), Ministry of Jal Shakti, Government of India (managed by NWIC).
2. **Machine Learning Intelligence**: Employs Scikit-Learn Random Forest classifiers trained on soil N-P-K, pH, temperature, humidity, and rainfall to deliver deterministic crop suitability rankings across 22 crop classes.
3. **Real-Time Weather Telemetry**: Implements an async OpenWeather REST integration backed by a database-level caching layer (60-min TTL) to ensure high responsiveness and zero API rate-limit bottlenecks.
4. **Resilient AI Reasoning**: Leverages Google Gemini 2.5 Flash to synthesize complex agronomic variables into structured, farmer-friendly explanation reports, protected by a 100% deterministic offline fallback engine.
5. **Security & Role-Based Access**: Built on OAuth2 password grant flows, dual JWT token authorization (Access/Refresh), bcrypt password hashing, and user enumeration protection.

---

## 2. Global System Architecture

AquaMind AI is engineered around a **Dual-Container Microservice Architecture** orchestrated via Docker Compose. The system strictly separates presentation logic from business intelligence, machine learning inference, and data persistence.

```mermaid
graph TD
    Client[User / Web Browser] -->|HTTP / HTTPS| StreamlitUI[Streamlit Frontend Container :8501]
    StreamlitUI -->|Async REST API calls| FastAPIBackend[FastAPI Backend Container :8000]
    
    subgraph Backend Microservice
        FastAPIBackend --> AuthModule[OAuth2 / JWT Security]
        FastAPIBackend --> CropPredictor[ML Crop Prediction Engine]
        FastAPIBackend --> GroundwaterEngine[Hydro-Geological Evaluation Engine]
        FastAPIBackend --> WeatherService[Weather Telemetry & Cache Service]
        FastAPIBackend --> AIService[Gemini 2.5 Flash & Fallback Shield]
    end

    subgraph Data & External Services
        FastAPIBackend -->|AsyncPG / SQLAlchemy 2.0| PostgreSQL[(PostgreSQL Database :5432)]
        WeatherService -->|REST HTTP| OpenWeatherAPI[OpenWeather Map API]
        AIService -->|Google GenAI SDK| GeminiAPI[Google Gemini 2.5 Flash]
        CropPredictor -->|Joblib Serialization| PKLModel[Random Forest Model Artifacts]
    end
```

---

## 3. Frontend Architecture

The frontend is built using **Streamlit 1.32+** and organized as a modular, multi-page application.

### 3.1 Directory Layout (`frontend/app`)
- **`main.py`**: Entry point handling session state initialization, routing, navigation sidebar, and page dispatching.
- **`pages/`**: Isolated view modules handling user interactions:
  - `landing.py`: Public product showcase, value proposition, and quick platform access.
  - `login.py` & `register.py`: User authentication, token management, and account creation.
  - `dashboard.py`: Central executive summary dashboard for logged-in users.
  - `groundwater_analytics.py`: Aquifer safety metrics, historical drawdown charts, and CGWB depth analysis.
  - `crop_recommendation.py`: Interactive input form for soil NPK, pH, and climate parameters to query ML recommendations.
  - `ai_explanation.py`: Interactive 10-section agronomic explanation generator powered by Gemini 2.5 Flash.
  - `weather_insights.py`: Live telemetry, district weather caching displays, and atmospheric metrics.
  - `interactive_map.py`: Spatial visualization of district aquifers, rainfall intensity, and crop suitability zones.
  - `reports.py` & `final_report.py`: Comprehensive report generator and downloadable PDF exporter (ReportLab).
  - `settings.py` & `user_management.py`: Profile preferences, system theme configuration, and admin user RBAC controls.
- **`components/`**: Reusable UI cards, metrics banners, navigation bars, and chart containers.
- **`services/`**: API client abstraction handling HTTP requests to the backend (`api_client.py`).
- **`state/`**: Session state wrappers managing user authentication tokens, active district, and prediction state.
- **`styles/`**: Custom HSL CSS injection tokens ensuring sleek dark mode, consistent padding, and typography overrides.

### 3.2 PDF Export Subsystem
The frontend includes a custom **ReportLab** document generation pipeline that compiles agronomic data, weather telemetry, ML suitabilities, and AI explanation reports into structured, print-ready PDF documents.

---

## 4. Backend Architecture

The backend is built with **FastAPI 0.110+** running on **Python 3.12** and **Uvicorn**, implementing the **Repository-Service-Controller** architectural pattern.

### 4.1 Layer Responsibilities
1. **Routers / Controllers (`backend/app/api/`)**: Endpoint routing, request validation via Pydantic, HTTP response serialization, and status code assignment.
2. **Business Services (`backend/app/services/`)**: Orchestrates business rules, ML inference invocations, external API integration, and transaction flow.
3. **Repositories (`backend/app/repositories/`)**: Encapsulates database access methods using SQLAlchemy 2.0 Async sessions.
4. **Schemas (`backend/app/schemas/`)**: Strongly typed Pydantic models for incoming payload validation and outgoing response filtering.
5. **Models (`backend/app/models/`)**: SQLAlchemy ORM entity definitions mapping database tables.
6. **Core (`backend/app/core/`)**: Configuration settings loading, security utilities, global error handling, and structured logging.

---

## 5. Authentication & Security Architecture

AquaMind AI uses industry-standard security primitives for identity management and data protection.

```
+--------------------------------------------------------------------------+
|                     OAuth2 Password Flow + Dual JWT                      |
+--------------------------------------------------------------------------+
  User Request
  (username/password) ---> [ POST /api/v1/auth/login ]
                                   |
                                   v
                         Validates Password (bcrypt)
                                   |
                                   v
                   Generates Dual Token Response:
                   1. Access Token  (JWT, Short-lived: 30 min)
                   2. Refresh Token (JWT, Long-lived: 7 days)
                                   |
                                   v
  Protected Requests  ---> [ Header: Authorization: Bearer <access_token> ]
```

### 5.1 Security Specifications
- **Password Hashing**: `bcrypt` via `passlib` with configurable work factor.
- **Access Tokens**: HMAC-SHA256 (HS256) signed JWT tokens with 30-minute expiration containing user ID and role claims.
- **Refresh Tokens**: HMAC-SHA256 signed JWT tokens with 7-day expiration for seamless access renewal via `POST /api/v1/auth/refresh`.
- **Role-Based Access Control (RBAC)**: System supports `Admin`, `Analyst`, and `Farmer/User` roles, enforced via FastAPI dependencies (`get_current_user`, `get_current_active_admin`).
- **User Enumeration Defense**: Authentication failures return identical generic error messages (`Invalid credentials`).

---

## 6. Database Architecture

The system uses **PostgreSQL 15** managed through **SQLAlchemy 2.0 Async ORM** with **Alembic** schema migrations.

### 6.1 Entity-Relationship Schema

```
                       +--------------------+
                       |       Users        |
                       +--------------------+
                       | id (PK, UUID)      |
                       | email (Unique)     |
                       | hashed_password    |
                       | full_name          |
                       | role               |
                       | is_active          |
                       | created_at         |
                       +---------+----------+
                                 | 1
                                 |
                                 | 1
                       +---------+----------+
                       |  UserPreferences   |
                       +--------------------+
                       | id (PK)            |
                       | user_id (FK)       |
                       | preferred_district |
                       | theme              |
                       +--------------------+

  +-------------------+       +--------------------+       +--------------------+
  |     Districts     |       |    Groundwater     |       |   Weather Cache    |
  +-------------------+       +--------------------+       +--------------------+
  | id (PK)           | 1   * | id (PK)            | 1   * | id (PK)            |
  | name              |<----->| district_id (FK)   |<----->| district_id (FK)   |
  | state             |       | year               |       | temp, humidity     |
  | latitude, long.   |       | pre_monsoon_depth  |       | pressure, wind     |
  | baseline_npk      |       | post_monsoon_depth |       | description        |
  +-------------------+       | safety_category    |       | created_at (TTL)   |
                              +--------------------+       +--------------------+

  +-------------------+       +--------------------+       +--------------------+
  |       Crops       |       |     AI Reports     |       |    Chat Messages   |
  +-------------------+       +--------------------+       +--------------------+
  | id (PK)           |       | id (PK, UUID)      |       | id (PK, UUID)      |
  | name              |       | user_id (FK)       |       | conversation_id    |
  | npk_ranges        |       | district_id (FK)   |       | sender (user/ai)   |
  | optimal_ph        |       | report_json        |       | content            |
  | water_req_mm      |       | fallback_used      |       | created_at         |
  +-------------------+       +--------------------+       +--------------------+
```

---

## 7. Core Subsystem Modules

### 7.1 Weather Module
- **Live Telemetry & Caching**: Requests live data from OpenWeather API for specified district coordinates.
- **Cache Strategy**:
  1. Frontend calls `GET /api/v1/weather/live/{district_id}`.
  2. Backend queries `weather_cache` for the latest record matching `district_id`.
  3. If `created_at` is within `WEATHER_CACHE_MINUTES` (default 60 min), backend returns cached data immediately.
  4. If cache is expired or missing, backend fetches live data from OpenWeather, saves a new record to `weather_cache`, and returns it.
- **Fault Tolerance**: On network or API key error, returns explicit `None` fields. The frontend renders `--` visual fallbacks rather than fabricating false default numbers.

### 7.2 Groundwater Analytics Module
- **Data Ingestion**: Ingests the **Ground Water Level (Telemetry – Six Hourly / Hourly) Dataset (2021–2025)**, published on the **National Water Data Portal (NWDP)** by the **Central Ground Water Board (CGWB)**, Ministry of Jal Shakti, Government of India (managed by the **National Water Informatics Centre (NWIC)**).
- **Safety Classification Matrix**:
  - `Healthy`: Aquifer depth < 5.0m below ground level.
  - `Moderate`: Aquifer depth 5.0m – 10.0m.
  - `Deep`: Aquifer depth 10.0m – 20.0m.
  - `Very Deep`: Aquifer depth > 20.0m.
- **Analytics & Validation**: Evaluates annual drawdown rates, net recharge estimates, and runs validation against regional dataset suites (e.g., Rajasthan Validation Suite).

### 7.3 Crop Recommendation Module
- **Engine**: Scikit-Learn Random Forest Classifier trained on soil and environmental features:
  - Inputs: Nitrogen (N), Phosphorus (P), Potassium (K), Temperature (°C), Humidity (%), pH, Rainfall (mm).
  - Target: 22 crop classes (`rice`, `maize`, `chickpea`, `kidneybeans`, `pigeonpeas`, `mothbeans`, `mungbean`, `blackgram`, `lentil`, `pomegranate`, `banana`, `mango`, `grapes`, `watermelon`, `muskmelon`, `apple`, `orange`, `papaya`, `coconut`, `cotton`, `jute`, `coffee`).
- **Lifecycle**: Lazy-loaded singleton service (`crop_prediction_service`) pre-warmed during FastAPI startup to eliminate cold-start latency on first request.

### 7.4 AI Explanation & Assistant Module
- **Engine**: Google Gemini 2.5 Flash SDK (`google-genai`).
- **Report Generation**: Synthesizes inputs into a structured 10-section report:
  1. Executive Summary & Action Plan
  2. Hydro-Geological & Aquifer Safety Evaluation
  3. Real-Time Weather & Seasonal Outlook
  4. Crop Selection & Agronomic Rationale
  5. Irrigation & Water Budgeting Strategy
  6. Soil Chemistry & NPK Management
  7. Climate & Pest Risk Mitigation
  8. Economic & Market Viability Analysis
  9. Sustainable Conservation Recommendations
  10. Actionable Next Steps for Farmers
- **Deterministic Fallback Shield**: If Gemini API call fails (timeout, rate limit, quota, network error), the backend invokes a 100% deterministic fallback generator. This ensures guaranteed response delivery under any system condition.

---

## 8. API Architecture & Endpoint Specification

All application endpoints are prefixed with `/api/v1`.

| Prefix | Endpoint | Method | Description | Auth Required |
| :--- | :--- | :--- | :--- | :--- |
| `/health` | `/health` | `GET` | System & DB health check | No |
| `/api/v1/auth` | `/login` | `POST` | OAuth2 password login, returns JWT tokens | No |
| `/api/v1/auth` | `/register` | `POST` | User account registration | No |
| `/api/v1/auth` | `/refresh` | `POST` | Refresh access token using refresh token | No |
| `/api/v1/auth` | `/me` | `GET` | Get current user profile | Yes |
| `/api/v1/users` | `/` | `GET` | List all users (Admin only) | Yes (Admin) |
| `/api/v1/district` | `/` | `GET` | Fetch list of districts with baselines | Yes |
| `/api/v1/crop` | `/predict` | `POST` | Predict top crop recommendations | Yes |
| `/api/v1/crop` | `/` | `GET` | Fetch crop parameter database | Yes |
| `/api/v1/weather` | `/live/{district_id}` | `GET` | Fetch live or cached district weather | Yes |
| `/api/v1/groundwater` | `/district/{district_id}` | `GET` | Fetch groundwater observations & status | Yes |
| `/api/v1/groundwater` | `/predict-drawdown` | `POST` | Calculate projected seasonal drawdown | Yes |
| `/api/v1/ai-reports` | `/generate` | `POST` | Generate Gemini 2.5 explanation report | Yes |
| `/api/v1/ai-reports` | `/history` | `GET` | Fetch past generated reports | Yes |

---

## 9. Comprehensive Folder Structure

```
AquaMind-AI/
├── .env                       # Local root environment secrets (Git-ignored)
├── .env.example               # Template environment configuration
├── .gitignore                 # Version control exclusions
├── docker-compose.yml         # Container orchestration manifest
├── requirements.txt           # Global developer python requirements
├── ARCHITECTURE.md            # Legacy architecture summary
├── README.md                  # Project landing guide
├── docs/                      # Global documentation root
│   └── AquaMind_AI_Architecture.md # Master blueprint (this document)
├── backend/                   # Backend FastAPI Microservice
│   ├── Dockerfile
│   ├── alembic.ini
│   ├── requirements.txt
│   ├── alembic/               # Database migrations
│   ├── app/
│   │   ├── main.py            # FastAPI entry point & router aggregation
│   │   ├── ai/                # AI report generators & prompts
│   │   ├── api/               # API route controllers
│   │   ├── core/              # Config, security, exceptions, logger
│   │   ├── database/          # Async engine & session management
│   │   ├── integrations/      # OpenWeather & Gemini SDK clients
│   │   ├── middleware/        # CORS & security middleware
│   │   ├── ml/                # Scikit-learn model loading helpers
│   │   ├── models/            # SQLAlchemy ORM database models
│   │   ├── repositories/      # Database CRUD repositories
│   │   ├── schemas/           # Pydantic validation schemas
│   │   ├── services/          # Core business logic services
│   │   └── utils/             # Helper utilities
│   ├── models/                # Serialized .pkl ML model files
│   └── tests/                 # Pytest suite for backend API
├── frontend/                  # Frontend Streamlit Microservice
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py            # Streamlit multi-page dispatcher
│       ├── assets/            # Static images & logos
│       ├── auth/              # Auth wrappers & token handling
│       ├── components/        # Reusable Streamlit UI components
│       ├── config/            # Frontend application constants
│       ├── core/              # Core UI helpers
│       ├── pages/             # Individual view dashboards & tools
│       ├── services/          # Backend API client (`api_client.py`)
│       ├── state/             # Session state managers
│       └── styles/            # CSS theme tokens & overrides
├── datasets/                  # Ground water & crop chemistry datasets
├── models/                    # Root ML model artifacts
└── notebooks/                 # Data exploration & training notebooks
```

---

## 10. Coding Standards & Naming Conventions

To maintain code quality, maintainability, and clean architecture across the team, all contributions must follow these conventions:

### 10.1 Python Standards
- **Style Guide**: Strict adherence to **PEP 8**.
- **Type Annotations**: Mandatory explicit type hints for all function parameters and return types (`def predict_crop(request: CropPredictionRequest) -> CropPredictionResponse:`).
- **Asynchronous I/O**: Use `async`/`await` for all database calls and external HTTP queries. Do not execute blocking sync calls inside async routes.
- **Documentation**: All public modules, services, and functions must include Google-style docstrings.

### 10.2 Naming Conventions
- **Files & Modules**: `snake_case.py` (e.g., `groundwater_service.py`)
- **Classes**: `PascalCase` (e.g., `CropPredictionService`)
- **Functions & Variables**: `snake_case` (e.g., `calculate_aquifer_recharge`)
- **Constants**: `UPPER_SNAKE_CASE` (e.g., `WEATHER_CACHE_MINUTES`)
- **Database Tables**: Plural `snake_case` (e.g., `users`, `weather_cache`, `ai_reports`)
- **Database Columns**: `snake_case` (e.g., `pre_monsoon_depth`, `is_active`)
- **API Routes**: Lowercase RESTful paths with hyphens or underscores (e.g., `/api/v1/ai-reports/generate`)

### 10.3 Error Handling
- Never use bare `except:` blocks or swallow exceptions silently.
- Throw custom domain exceptions defined in `app.core.exceptions`.
- All API exceptions must return structured JSON errors with an appropriate HTTP status code (`400`, `401`, `403`, `404`, `422`, `500`).

---

## 11. Version History

| Version | Release Date | Summary of Changes |
| :--- | :--- | :--- |
| `v0.1.0` | Jan 2026 | Initial proof-of-concept for ML Crop Suitability prediction model. |
| `v0.5.0` | Mar 2026 | Added CGWB groundwater dataset ingestion & aquifer safety classifier. |
| `v0.8.0` | May 2026 | Implemented FastAPI backend, PostgreSQL AsyncPG integration, and OpenWeather cache. |
| `v0.9.0` | Jun 2026 | Integrated Streamlit frontend UI, OAuth2/JWT security flow, and ReportLab PDF export. |
| `v1.0.0` | Jul 2026 | Production release: Gemini 2.5 Flash report generation with deterministic fallback shield, full Docker Compose deployment, and master architecture blueprint. |

---

## 12. Overall Product Roadmap

```mermaid
timeline
    title AquaMind AI Strategic Roadmap
    Phase 1 (Completed) : Core ML Crop Suitability : FastAPI Backend Setup : PostgreSQL Async ORM
    Phase 2 (Completed) : CGWB Groundwater Analytics : Aquifer Safety Classifier : Weather Caching Layer
    Phase 3 (Completed) : Streamlit UI Integration : OAuth2 & JWT Security : ReportLab PDF Generator
    Phase 4 (Completed) : Gemini 2.5 Flash Reports : Fallback Shield Engine : Docker Compose Microservices
    Phase 5A (Q3 2026)  : Real-Time IoT Sensor Telemetry (Soil Moisture, NPK IoT Nodes)
    Phase 5B (Q4 2026)  : Satellite Remote Sensing Integration (Sentinel-2 NDVI Vegetation Index)
    Phase 5C (Q1 2027)  : Atmospheric Forecasting & Multi-Day Precipitation Accumulation Models
    Phase 5D (Q2 2027)  : Multi-Tenant Enterprise RBAC & Mobile PWA Application
```

### 12.1 Detailed Upcoming Phase Goals
- **Phase 5A — IoT Sensor Integration**: Enable direct telemetry ingestion from field IoT devices (soil moisture, pH sensors, automated weather stations) via MQTT / HTTP webhooks into backend `sensors.py` routers.
- **Phase 5B — Remote Sensing & Satellite NDVI**: Ingest Copernicus Sentinel-2 satellite imagery to compute real-time NDVI (Normalized Difference Vegetation Index) maps over crop zones.
- **Phase 5C — Advanced Weather Forecasting**: Extend `weather.py` with multi-day precipitation forecasting and evapotranspiration calculations.
- **Phase 5D — Enterprise Multi-Tenancy & Mobile PWA**: Expand RBAC for agricultural cooperatives, multi-farm management, and progressive web app offline caching.
