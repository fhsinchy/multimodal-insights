from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    SPACES_KEY: str
    SPACES_SECRET: str
    SPACES_ENDPOINT: str
    SPACES_BUCKET: str

    GROQ_API_KEY: str

    MONGODB_URI: str
    MONGODB_DB: str = "multimodal_insights"

    class Config:
        env_file = ".env"


settings = Settings()
