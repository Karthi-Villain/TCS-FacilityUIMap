"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed runtime configuration for the Facility Map backend."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AP Community 360 Facility Map API"
    app_base_path: str = ""
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    serve_frontend: bool = True
    frontend_dist_dir: Path = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"

    data_source: Literal["csv", "impala"] = "csv"
    sample_csv_path: Path = Path(r"D:\Office\FM\query-impala-380405.csv")
    boundaries_dir: Path = Path(__file__).resolve().parent.parent / "data" / "boundaries"

    # Impala + Kerberos GSSAPI settings
    impala_host: str = "impala.datalake.ap.gov.in"
    impala_port: int = 21050
    impala_use_ssl: bool = True
    impala_auth_mechanism: str = "GSSAPI"
    impala_kerberos_service_name: str = "impala"
    krb5_principal: str = ""
    krb5_ktname: str = ""

    # Security & Caching
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    cache_ttl_seconds: int = 30
    api_rate_limit_max_rows: int = 5000

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def normalized_base_path(self) -> str:
        cleaned = self.app_base_path.strip().strip("/")
        return f"/{cleaned}" if cleaned else ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
