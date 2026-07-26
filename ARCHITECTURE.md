# AquaMind AI Architecture

## Overview
AquaMind AI is a platform leveraging artificial intelligence for sustainable agriculture and water management.

## Weather Module

### Current MVP (Live Weather Cache)
The MVP architecture integrates with OpenWeather API to provide real-time weather telemetry for selected districts. 
To optimize API usage and enhance performance, a database-level caching strategy is implemented.

- **Data Flow**: Frontend requests live weather via `GET /weather/live/{district_id}`.
- **Cache Strategy**: The backend checks the most recently created weather record (`created_at`). 
  - If the record age is within the configured `WEATHER_CACHE_MINUTES` (default 60 minutes), the cached record is returned.
  - If the cache has expired, a new request is made to OpenWeather, and a new record is appended to the database.
- **Error Handling**: On failure to connect or retrieve data, the backend will return an error, and the frontend gracefully handles it by returning `None` values and displaying visual fallbacks (`--` or `Unavailable`), ensuring no fabricated defaults are shown to the user.

### Future Enhancements

#### Phase 5C: Weather Forecasting
Multi-day weather forecasting and precipitation accumulation analytics are currently scheduled for **Phase 5C**. 
- The backend `GET /weather/forecast` endpoint is **not** currently implemented.
- Future phases will introduce forecasting models and extended metrics.
