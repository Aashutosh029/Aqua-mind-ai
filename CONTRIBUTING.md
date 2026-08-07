# Contributing to AquaMind AI

First off, thank you for considering contributing to AquaMind AI! Projects like this rely on community contributions to advance sustainable agriculture and hydrogeological intelligence.

## Code of Conduct

This project and everyone participating in it is governed by the [AquaMind AI Code of Conduct](CODE_OF_CONDUCT.md). By participating, you are expected to uphold this code.

## How Can I Contribute?

### Reporting Bugs
Before creating bug reports, please check existing issues. When creating a bug report, please include:
- A clear, descriptive title
- Steps to reproduce the behavior
- Expected vs. actual behavior
- Screenshots or log tracebacks where applicable
- Your environment specifications (Python version, OS, Docker version)

### Suggesting Enhancements
Feature requests are tracked as GitHub issues. Provide:
- A clear title and summary of the feature
- The scientific or UX justification for the feature
- Proposed implementation details if known

### Pull Requests
1. Fork the repository and create your branch from `main`:
   ```bash
   git checkout -b feature/my-amazing-feature
   ```
2. Set up local development virtual environments:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Ensure code formatting and standards conform to `.editorconfig`.
4. Add automated unit/integration tests for any new features.
5. Verify tests and imports:
   ```bash
   pytest backend/tests
   ```
6. Submit your Pull Request targeting `main`.

## Development Guidelines

- **Zero Model Retraining without Peer Review**: Do not modify production ML artifacts in `backend/models/` without approval from the ML Lead.
- **Backward Compatibility**: Preserve existing FastAPI backend REST schemas and Streamlit state contracts.
- **Accessibility & UX**: All frontend UI changes must adhere to WCAG AA contrast standards ($\ge 4.5:1$).

Thank you for building the future of agricultural decision intelligence!
