# MafAI — Telegram AI bot

## Файлы
- `main.py` — webhook Telegram и подключение к совместимому с OpenAI Chat Completions ИИ API.
- `requirements.txt` — зависимости.
- `render.yaml` — конфигурация Render.

## Переменные окружения Render
Добавьте в Render → ваш сервис → Environment:

- `TELEGRAM_TOKEN` — токен от BotFather (никому не отправляйте).
- `WEBHOOK_SECRET` — длинная случайная строка для защиты webhook.
- `PUBLIC_URL` — полный адрес Render-сервиса, например `https://ваш-сервис.onrender.com`.
- `LLM_BASE_URL` — базовый URL провайдера ИИ API, без `/chat/completions`.
- `LLM_API_KEY` — ключ этого ИИ-провайдера.
- `MODEL_NAME` — точное имя модели у провайдера.
- `BOT_USERNAME` — username бота без символа @.

## Важно
Render сам по себе не предоставляет языковую модель. До заполнения `LLM_BASE_URL`,
`LLM_API_KEY` и `MODEL_NAME` бот не сможет генерировать ответы.
Укажите совместимый API endpoint. Не публикуйте токены и ключи в GitHub.
На бесплатном Render сервис может засыпать, а память в этом шаблоне временная.
