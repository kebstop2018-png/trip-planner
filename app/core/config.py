from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", hide_input_in_errors=True)
    secret_key: SecretStr = Field(min_length=32)
    postgres_password: SecretStr = Field(min_length=1)
    rate_limit_enabled: bool = True


settings = Settings()
