# AquaMind AI Frontend Application

This directory contains the Streamlit frontend application for the AquaMind AI platform.

## Architecture Overview

The frontend is structured to be modular, maintainable, and scalable:

```
frontend/
├── app/
│   ├── assets/          # Static files (images, icons, custom CSS)
│   ├── components/      # Reusable UI widgets and layout modules
│   │   ├── common/      # Basic UI elements (buttons, inputs)
│   │   ├── layout/      # Page layout modules (sidebar, header)
│   │   ├── cards/       # UI cards for data metrics and recommendations
│   │   └── feedback/    # UI feedback elements (alerts, loading spinners)
│   ├── config/          # Environment configuration mapping
│   ├── pages/           # Streamlit view pages mapped to routers
│   ├── services/        # Service layer for connecting to API endpoints
│   ├── state/           # Streamlit session state management schema
│   ├── styles/          # Custom theme mappings and injection helpers
│   ├── utils/           # Utility helpers (formatters, validators)
│   └── main.py          # Main Streamlit application entry point
├── requirements.txt     # Python dependency list
├── .env                 # Environment variables configuration
└── README.md            # Architecture documentation (this file)
```

## Running the Application

To run the Streamlit application:

```bash
# Navigate to the frontend directory
cd frontend

# Run the streamlit application
streamlit run app/main.py
```
