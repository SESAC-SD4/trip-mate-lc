from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

    DB_URL: str
    ANTHROPIC_API_KEY: str
    VOYAGE_API_KEY: str
    DATA_GO_KR_KEY: str = ''


settings = Settings()
