"""
App ki saari settings yahan se aati hain (.env file se).
Test karte waqt aap .env.example ko copy kar ke .env bana lena.
"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    mongo_uri: str = "mongodb://localhost:27017"
    database_name: str = "food_delivery_db"

    jwt_secret_key: str = "change_this_to_a_long_random_secret_string"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    class Config:
        env_file = ".env"


settings = Settings()
