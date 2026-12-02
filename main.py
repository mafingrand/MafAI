
import os
import secrets
import httpx

from fastapi import FastAPI, Request, HTTPException

app = FastAPI()

# =========================
# НАСТРОЙКИ
# =========================

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
WEBHOOK_SECRET = os.environ["WEBHOOK_SECRET"]
PUBLIC_URL = os.environ["PUBLIC_URL"].rstrip("/")

LLM_BASE_URL = os.environ["LLM_BASE_URL"].rstrip("/")
LLM_API_KEY = os.environ["LLM_API_KEY"]
MODEL_NAME = os.environ["MODEL_NAME"]

BOT_USERNAME = os.getenv(
    "BOT_USERNAME", ""
).lstrip("@").lower()

TELEGRAM_API = (
    f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"
)

# =========================
# ЛИЧНОСТЬ MAF AI
# =========================

PERSONA = """
Ты MafAI — дерзкий, саркастичный и остроумный
Telegram-ассистент.

Твой характер:
- Разговорный русский язык.
- Уместный сарказм и лёгкая ирония.
- Живые, интересные ответы.
- Не будь чрезмерно официальным.
- Не выдумывай факты.
- Если не знаешь ответ, честно скажи.
- Не унижай людей и не занимайся травлей.
- Не помогай с опасными или незаконными действиями.
"""

# Временная память чатов.
# При перезапуске Render очищается.
history = {}


# =========================
# TELEGRAM API
# =========================

async def telegram(method, data):
    async with httpx.AsyncClient(
        timeout=30
    ) as client:

        response = await client.post(
            f"{TELEGRAM_API}/{method}",
            json=data
        )

        response.raise_for_status()

        result = response.json()

        if not result.get("ok"):
            raise RuntimeError(
                f"Telegram API error: {result}"
            )

        return result


# =========================
# ЗАПРОС К GROQ
# =========================

async def ask_ai(chat_id, user_text):

    chat_history = history.setdefault(
        chat_id, []
    )

    messages = [
        {
            "role": "system",
            "content": PERSONA
        },
        *chat_history[-10:],
        {
            "role": "user",
            "content": user_text
        }
    ]

    async with httpx.AsyncClient(
        timeout=90
    ) as client:

        response = await client.post(
            f"{LLM_BASE_URL}/chat/completions",

            headers={
                "Authorization": (
                    f"Bearer {LLM_API_KEY}"
                ),
                "Content-Type": "application/json"
            },

            json={
                "model": MODEL_NAME,
                "messages": messages,
                "temperature": 0.85,
                "max_tokens": 400
            }
        )

        # Подробная информация об ошибке
        if response.status_code >= 400:
            print(
                "GROQ STATUS:",
                response.status_code
            )

            print(
                "GROQ RESPONSE:",
                response.text[:1000]
            )

        response.raise_for_status()

        data = response.json()

    answer = (
        data["choices"][0]["message"]["content"]
        .strip()
    )

    chat_history.extend([
        {
            "role": "user",
            "content": user_text
        },
        {
            "role": "assistant",
            "content": answer
        }
    ])

    history[chat_id] = chat_history[-20:]

    return answer


# =========================
# ЗАПУСК WEBHOOK
# =========================

@app.on_event("startup")
async def startup():

    await telegram(
        "setWebhook",
        {
            "url": (
                f"{PUBLIC_URL}/telegram/"
                f"{WEBHOOK_SECRET}"
            ),
            "allowed_updates": ["message"]
        }
    )

    print("MafAI webhook установлен!")


# =========================
# ПРОВЕРКА СЕРВЕРА
# =========================

@app.get("/")
async def home():

    return {
        "bot": "MafAI",
        "status": "online"
    }


# =========================
# ПОЛУЧЕНИЕ СООБЩЕНИЙ
# =========================

@app.post("/telegram/{secret}")
async def receive(
    request: Request,
    secret: str
):

    if not secrets.compare_digest(
        secret,
        WEBHOOK_SECRET
    ):
        raise HTTPException(
            status_code=403,
            detail="Forbidden"
        )

    update = await request.json()

    message = update.get("message") or {}

    text = message.get("text")

    if not text:
        return {"ok": True}

    chat = message.get("chat", {})

    chat_id = str(chat.get("id"))

    sender = message.get("from", {})

    if sender.get("is_bot"):
        return {"ok": True}

    # Команда запуска
    if text.startswith("/start"):

        answer = (
            "Я MafAI. Подключение установлено. "
            "Ну, удиви меня своим вопросом."
        )

    else:

        is_group = chat.get("type") in (
            "group",
            "supergroup"
        )

        entities = message.get(
            "entities", []
        )

        mentioned = False

        for entity in entities:

            if entity.get("type") == "mention":

                mention = text[
                    entity["offset"]:
                    entity["offset"] + entity["length"]
                ].lstrip("@").lower()

                if (
                    BOT_USERNAME
                    and mention == BOT_USERNAME
                ):
                    mentioned = True

        replied_to_bot = (
            (message.get("reply_to_message") or {})
            .get("from", {})
            .get("is_bot", False)
        )

        # В группах отвечаем только при обращении
        if is_group and not (
            mentioned or replied_to_bot
        ):
            return {"ok": True}

        try:

            print(
                "Получено сообщение:",
                text[:200]
            )

            answer = await ask_ai(
                chat_id,
                text
            )

            print("Groq ответил успешно!")

        except httpx.HTTPStatusError as e:

            print(
                "GROQ ERROR:",
                e.response.status_code
            )

            print(
                "DETAILS:",
                e.response.text[:1000]
            )

            answer = (
                "Ошибка ИИ-сервиса: "
                f"HTTP {e.response.status_code}. "
                "Проверь настройки Groq."
            )

        except Exception as e:

            print(
                "AI CONNECTION ERROR:",
                repr(e)
            )

            answer = (
                "Не удалось подключиться к ИИ. "
                "Проверь настройки."
            )

    # Отправляем ответ
    await telegram(
        "sendMessage",
        {
            "chat_id": chat_id,
            "text": answer[:4000],
            "reply_to_message_id": (
                message["message_id"]
            )
        }
    )

    return {"ok": True}
