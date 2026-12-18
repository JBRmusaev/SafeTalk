from sqlalchemy import create_engine
from sqlalchemy import URL
from dotenv import load_dotenv
import os


# Загружаем данные от бд в память
load_dotenv()

# Создаём ссылку для подключения к бд
database_url = URL.create(
    drivername="postgresql+psycopg",
    username=os.getenv("DB_USERNAME"),
    password=os.getenv("DB_PASSWORD"),
    port=os.getenv("DB_PORT"),
    database=os.getenv("DB_DATABASE"),
    host=os.getenv("DB_HOST")
)

engine = create_engine(database_url)