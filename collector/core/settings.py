import os
from dataclasses import dataclass
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]


def load_env_file(path: Path) -> None:
    if not path.exists():
        return

    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


load_env_file(ROOT_DIR / ".env")


ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
CITYBIKES_URL = "https://api.citybik.es/v2/networks/{network}?fields=stations"

HOURLY_VARIABLES = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "wind_speed_10m",
    "surface_pressure",
]


@dataclass(frozen=True)
class CityConfig:
    name: str
    label: str
    latitude: float
    longitude: float
    timezone: str
    network: str


CITIES = [
    CityConfig(
        name="washington",
        label="Washington DC",
        latitude=38.9072,
        longitude=-77.0369,
        timezone="America/New_York",
        network="capital-bikeshare",
    ),
    CityConfig(
        name="los_angeles",
        label="Los Angeles",
        latitude=34.0522,
        longitude=-118.2437,
        timezone="America/Los_Angeles",
        network="metro-bike-share",
    ),
    CityConfig(
        name="san_francisco",
        label="San Francisco",
        latitude=37.7749,
        longitude=-122.4194,
        timezone="America/Los_Angeles",
        network="bay-wheels",
    ),
]


@dataclass(frozen=True)
class RuntimeSettings:
    backfill_hour: int = int(os.getenv("BACKFILL_HOUR", "19"))
    backfill_minute: int = int(os.getenv("BACKFILL_MINUTE", "30"))
    collect_interval_minutes: int = int(os.getenv("COLLECT_INTERVAL_MINUTES", "60"))
    request_delay_seconds: int = int(os.getenv("REQUEST_DELAY_SECONDS", "5"))
    api_timeout_seconds: int = int(os.getenv("API_TIMEOUT_SECONDS", "120"))
    api_retries: int = int(os.getenv("API_RETRIES", "3"))
    retry_sleep_seconds: int = int(os.getenv("RETRY_SLEEP_SECONDS", "15"))
    postgres_db: str = os.getenv("POSTGRES_DB", os.getenv("POSTGRESQL_DATABASE", "urbanflow"))
    postgres_user: str = os.getenv("POSTGRES_USER", os.getenv("POSTGRESQL_USERNAME", "urbanflow"))
    postgres_password: str = os.getenv("POSTGRES_PASSWORD", os.getenv("POSTGRESQL_PASSWORD", "urbanflow"))
    postgres_host: str = os.getenv("POSTGRES_HOST", os.getenv("POSTGRESQL_HOST", "localhost"))
    postgres_port: int = int(os.getenv("POSTGRES_PORT", os.getenv("POSTGRESQL_PORT", "5432")))
    pgbouncer_host: str = os.getenv("PGBOUNCER_HOST", "localhost")
    pgbouncer_port: int = int(os.getenv("PGBOUNCER_PORT", "6432"))

    @property
    def database_url(self) -> str:
        return os.getenv(
            "DATABASE_URL",
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}@{self.pgbouncer_host}:{self.pgbouncer_port}/{self.postgres_db}",
        )

    @property
    def async_database_url(self) -> str:
        explicit = os.getenv("ASYNC_DATABASE_URL")
        if explicit:
            return explicit
        return self.database_url

    @property
    def alembic_database_url(self) -> str:
        return self.database_url


settings = RuntimeSettings()
