# AquaMind AI Backend

## Project Overview

AquaMind AI is an advanced backend service designed to handle data and machine learning processes related to aquatic environments. This backend powers the core platform functionality, such as pond management, environmental diagnosis, sensor data processing, and delivering intelligent recommendations.

## Backend Architecture

The backend is built with modern, high-performance Python tools:
- **Framework**: [FastAPI](https://fastapi.tiangolo.com/) for building fast and robust RESTful APIs.
- **ASGI Server**: [Uvicorn](https://www.uvicorn.org/) for serving the application.
- **ORM & Database**: [SQLAlchemy 2.x](https://www.sqlalchemy.org/) used as the primary ORM, seamlessly configured with SQLite for local development.
- **Data Validation**: [Pydantic v2](https://docs.pydantic.dev/) for strict data parsing and schema validation.
- **Security**: Built-in authentication utilities leveraging `passlib` (bcrypt) and PyJWT.

## Folder Structure

```text
backend/
├── app/
│   ├── api/             # API routers (endpoints for ponds, diagnosis, sensors, etc.)
│   ├── core/            # Core configuration, security, and logging settings
│   ├── database/        # Database setup, engine, and SQLAlchemy declarative base
│   └── main.py          # FastAPI application entry point
├── logs/                # Automatically generated application logs
├── .env                 # Environment variables (create this locally)
├── .env.example         # Sample environment variables file
├── requirements.txt     # Python package dependencies
└── README.md            # This documentation file
```

## Installation

### Virtual Environment Setup

It is highly recommended to use a virtual environment to manage dependencies locally.

1. **Create the virtual environment**:
   ```bash
   python -m venv venv
   ```

2. **Activate the virtual environment**:
   - On **Windows**:
     ```powershell
     venv\Scripts\activate
     ```
   - On **macOS / Linux**:
     ```bash
     source venv/bin/activate
     ```

### Install Dependencies

Install the required packages securely pinned for Python 3.12+ compatibility:
```bash
pip install -r requirements.txt
```

## Configuration

The application uses a `.env` file to manage configuration values such as the database URL, secret keys, and API keys.

1. Copy the sample environment file:
   ```bash
   cp .env.example .env
   ```
   *(On Windows Command Prompt, you can use `copy .env.example .env`)*

2. Open the newly created `.env` file and adjust the values as necessary for your local environment (e.g., ensuring `DEBUG=True` or keeping the default SQLite connection).

## Running the Application

To run the application locally in development mode with auto-reloading:

```bash
uvicorn app.main:app --reload
```

The application will start, and the API will be available at `http://127.0.0.1:8000`.

## API Documentation

FastAPI automatically generates interactive, modern API documentation based on OpenAPI standards. Once the server is running, you can explore the endpoints using the following URLs:

- **Swagger UI**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---
*Built for the AquaMind AI platform.*
