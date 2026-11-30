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

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def owner_id_set(self) -> set[int]:
        values: set[int] = set()
        for raw in self.owner_ids.split(","):
            raw = raw.strip()
            if raw.isdigit():
                values.add(int(raw))
        return values


settings = Settings()
