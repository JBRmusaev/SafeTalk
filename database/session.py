from sqlalchemy import create_engine
from sqlalchemy import URL
from dotenv import load_dotenv
import os


# Загружаем данные от бд в память
load_dotenv()

# Создаём ссылку для подключения к бд
database_url = URL.create(
    drivername="postgresql+psycopg",
    username=os.getenv("USERNAME"),
    password=os.getenv("PASSWORD"),
    port=os.getenv("PORT"),
    database=os.getenv("DATABASE"),
    host=os.getenv("HOST")
)

engine = create_engine(database_url)