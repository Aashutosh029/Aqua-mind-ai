# Changelog

All notable changes to the **AquaMind AI** project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-08-07

### Added
- **Rajasthan Decision Support Engine (RDSE)** post-inference decision layer scoring crops across 6 domain criteria (Regional 25%, Season 20%, Groundwater 20%, Weather 15%, Soil 10%, ML 10%).
- **CGWB / NRSC Standard GIS Groundwater Map**: Dual view modes (`Depth View (mbgl)` continuous blue-to-red color ramp vs `RDSE Risk View` 7-level classification).
- **Gemini AI Agricultural Advisory**: Natural language explanation generator and downloadable PDF recommendation reports (`reportlab`).
- **High-Contrast Accessibility & UI Redesign**: WCAG AAA compliant step progress bar and rank-indexed top 5 crop comparison matrix.
- **GitHub Release Assets**: Comprehensive `LICENSE`, `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `SECURITY.md`, `CITATION.cff`, and `.github` issue templates.

### Changed
- Standardized root `requirements.txt` to delegate modularly to `backend/requirements.txt` and `frontend/requirements.txt`.
- Optimized Docker build contexts via `.dockerignore` for root, backend, and frontend.
- Enforced cross-platform `LF` line endings via `.gitattributes` and editor formatting rules via `.editorconfig`.

### Security
- Audited repository for hardcoded credentials, API keys, and database passwords; confirmed 100% environment-driven configuration via `.env.example` templates.
