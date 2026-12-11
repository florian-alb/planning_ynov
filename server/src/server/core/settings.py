from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class APISettings(BaseSettings):
    API_PREFIX: str = "/api"
    DATABASE_URL: str = ""

    @field_validator("API_PREFIX")
    @classmethod
    def _a_prefix_the_router_can_mount(cls, value: str) -> str:
        if not value.startswith("/") or value.endswith("/"):
            raise ValueError(
                f"API_PREFIX must start with '/' and must not end with '/', got {value!r}"
            )

        return value


class Settings(APISettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        validate_default=True,
    )


settings = Settings()
