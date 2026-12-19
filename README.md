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


## 🚀 Установка и запуск на Ubuntu/Debian Linux

1) Переходим в директорию, где хотим создать проект (cd директория).
2) В этой же директории копируем репозиторий к себе (git clone "https://github.com/SML4545/SafeTalk")
3) Скачиваем пакет для установки виртуального окружения, если ещё не установлен
   (sudo apt update && sudo apt install -y python3-venv)
4) Устанавливаем виртуальное окружение в папке с проектом (python3 -m venv .venv)
5) Активируем виртуальное окружение (source .venv/bin/activate)
6) Устанавливаем библиотеки в venv (pip install -r requirements.txt)
7) Создаём в папке с проектом файл .env и заполняем его. (Шаблон заполнения ниже)
8) (По желанию) Создаём в проекте папку .vscode и создаём в этой папке файл settings.json и заполняем его (Шаблон ниже)

# Шаблон .env
```bash
# Для БД
DB_HOST=...
DB_PORT=...
DB_DATABASE=...
DB_USERNAME=...
DB_PASSWORD=...

# Для python
SECRET_KEY = aaa9879776a9aaafdsfsadfe
```

## Видеозвонки между разными сетями

Если прямое WebRTC-соединение блокируется сетью, подключите управляемый
Cloudflare TURN или свой публичный coturn. При повторной попытке SafeTalk
использует ретранслятор, если браузер получил данные для подключения к нему.

### Cloudflare Realtime TURN

В Cloudflare Dashboard откройте **Realtime → TURN Server** и создайте ключ.
В **Environment** сервиса SafeTalk на Render сохраните `CLOUDFLARE_TURN_KEY_ID` (ID ключа) и `CLOUDFLARE_TURN_KEY_SECRET` (его секрет), затем выполните деплой.
Используйте ключ TURN, показанный при создании, без общего API-токена аккаунта.
SafeTalk запрашивает у Cloudflare временные данные для двух участников, а
секрет остаётся на сервере. Создание комнат в этом режиме требует входа в
SafeTalk. Гости по-прежнему подключаются по приглашению.

### Собственный coturn

Включите на нём `use-auth-secret` и установите `static-auth-secret`. В Environment
сервиса SafeTalk на Render добавьте:

- `TURN_URLS` — адреса ретранслятора через запятую, например
  `turn:relay.example.com:3478?transport=udp,turns:relay.example.com:5349?transport=tcp`.
- `TURN_SHARED_SECRET` — значение `static-auth-secret` из конфигурации coturn.

После деплоя SafeTalk выдаёт участникам комнаты временные учётные данные TURN
по WebSocket. Общий секрет хранится на сервере. Настройте на ретрансляторе лимиты
трафика и сессий, особенно если гости могут создавать комнаты.
