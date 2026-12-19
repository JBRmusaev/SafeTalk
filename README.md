# SafeTalk
SafeTalk/
├── backend/
│   ├── app.py              # Запускает FastAPI и подключает обе части
│   ├── auth/
│   │   └── routes.py       # Напарник: регистрация, вход и выход
│   └── rooms/
│       └── routes.py       # Ты: комнаты, приглашения и WebSocket
├── frontend/
│   ├── index.html          # Ваш макет SafeTalk с голограммой
│   └── call.js             # Камера, микрофон и видеосвязь
├── requirements.txt
├── README.md

## Обновление хранения паролей

При регистрации SafeTalk сохраняет хеш Argon2id. Если в PostgreSQL уже есть
аккаунты, остановите старый сервер и выполните из корня проекта с настроенным
`.env`:

```bash
python -m pip install -r requirements.txt
python -m database.migrate_passwords
uvicorn backend.main:app --reload
```

Команда переводит старые пароли в хеши за одну транзакцию. Пользователи сохраняют
свои пароли. Команду можно запустить повторно. Для новой базы вместо миграции
выполните `python -m database.init`.
