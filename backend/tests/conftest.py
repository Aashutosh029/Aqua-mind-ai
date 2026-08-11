import os

# Set fallback non-production test environment variables before module imports/collection
os.environ.setdefault("SECRET_KEY", "ci-test-secret-key-for-running-pytest-suite-32bytes")
os.environ.setdefault("JWT_SECRET_KEY", "ci-jwt-test-secret-key-for-running-pytest-32bytes")
os.environ.setdefault("JWT_REFRESH_SECRET", "ci-jwt-refresh-test-secret-key-for-pytest-32bytes")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/aquamind_test")
