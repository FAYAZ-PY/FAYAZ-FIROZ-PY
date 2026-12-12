import os

from sqlalchemy import create_engine


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/scrum_db",
)

engine = create_engine(DATABASE_URL, echo=False)
