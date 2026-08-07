# AquaMind AI — Architecture Overview

AquaMind AI is an enterprise-grade Agricultural Decision Support System (DSS) designed specifically for Rajasthan's hyper-arid and semi-arid agro-climatic zones.

## System Architecture Diagram

```
                              ┌────────────────────────┐
                              │  User Interface (UI)   │
                              │ (Streamlit Frontend)   │
                              └───────────┬────────────┘
                                          │
                                          │ REST API (JSON)
                                          ▼
                              ┌────────────────────────┐
                              │  FastAPI Backend API   │
                              └───────────┬────────────┘
                                          │
                  ┌───────────────────────┼───────────────────────┐
                  ▼                       ▼                       ▼
      ┌───────────────────────┐ ┌───────────────────┐ ┌───────────────────────┐
      │ OpenWeather Map API   │ │ PostgreSQL / DB   │ │ Trained Machine       │
      │ Weather Integration   │ │ (Historical Data) │ │ Learning Models (.pkl)│
      └───────────────────────┘ └───────────────────┘ └───────────┬───────────┘
                                                                  │
                                                                  ▼
                                                      ┌───────────────────────┐
                                                      │ Rajasthan Decision    │
                                                      │ Support Engine (RDSE) │
                                                      └───────────────────────┘
```

## Core Service Layers

1. **Post-Inference Rajasthan Decision Support Engine (RDSE)**:
   Scores candidate crops across 6 multi-factorial weightings:
   - Regional Suitability ($25\%$)
   - Seasonal Fit ($20\%$)
   - Groundwater Safety ($20\%$)
   - Weather Alignment ($15\%$)
   - Soil Compatibility ($10\%$)
   - Machine Learning Confidence ($10\%$)

2. **Geospatial Groundwater Engine**:
   Provides continuous water table depth visualization and hydrological risk classification based on the **Ground Water Level (Telemetry – Six Hourly / Hourly) Dataset (2021–2025)**, published on the **National Water Data Portal (NWDP)** by the **Central Ground Water Board (CGWB)**, Ministry of Jal Shakti, Government of India (managed by the National Water Informatics Centre - NWIC).

3. **Generative Agronomic Advisory**:
   Translates multi-dimensional scoring vectors into natural language explanations via Google Gemini AI integration.
