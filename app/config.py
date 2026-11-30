from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    bot_token: str
    database_url: str
    owner_ids: str = ""
    emoji_home_id: str | None = None
    emoji_add_id: str | None = None
    emoji_ads_id: str | None = None
    emoji_admin_id: str | None = None
    emoji_help_id: str | None = None
    mini_app_allowed_origins: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def owner_id_set(self) -> set[int]:
        values: set[int] = set()
        for raw in self.owner_ids.split(","):
            raw = raw.strip()
            if raw.isdigit():
                values.add(int(raw))
        return values

    @property
    def mini_app_origins(self) -> list[str]:
        return [value.strip() for value in self.mini_app_allowed_origins.split(",") if value.strip()]


settings = Settings()
