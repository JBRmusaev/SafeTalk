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
└── .gitignore
