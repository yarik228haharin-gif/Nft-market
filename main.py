import hashlib
import hmac
import json
import os
import time
from urllib.parse import parse_qsl

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, HttpUrl

BOT_TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://yarik228haharin-gif.github.io")
MAX_AGE_SECONDS = int(os.getenv("INIT_DATA_MAX_AGE", "86400"))

app = FastAPI(title="NFT Market API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[WEBAPP_URL.rstrip("/")],
    allow_credentials=False,
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["Content-Type"],
)

class OfferData(BaseModel):
    amount: int = Field(gt=0, le=10**12)
    currency: str
    language: str
    display: str
    nfts: list[str] = Field(min_length=1, max_length=20)

class OfferRequest(BaseModel):
    initData: str = Field(min_length=1)
    offer: OfferData

def validate_init_data(init_data: str) -> dict:
    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = pairs.pop("hash", None)
    if not received_hash:
        raise HTTPException(401, "Telegram authorization is missing.")

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret_key = hmac.new(
        b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256
    ).digest()
    calculated_hash = hmac.new(
        secret_key, data_check_string.encode(), hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(calculated_hash, received_hash):
        raise HTTPException(401, "Telegram authorization is invalid.")

    auth_date = int(pairs.get("auth_date", "0"))
    if auth_date <= 0 or time.time() - auth_date > MAX_AGE_SECONDS:
        raise HTTPException(401, "Telegram session has expired.")

    try:
        user = json.loads(pairs["user"])
    except (KeyError, json.JSONDecodeError):
        raise HTTPException(401, "Telegram user data is missing.")

    return user

def valid_nft_url(value: str) -> bool:
    from urllib.parse import urlparse
    parsed = urlparse(value)
    return (
        parsed.scheme == "https"
        and parsed.hostname == "t.me"
        and (parsed.path.startswith("/nft/") or parsed.path.startswith("/gift/"))
    )

@app.get("/health")
async def health():
    return {"status": "ok", "service": "NFT Market API"}


@app.post("/api/offer")
async def submit_offer(request: OfferRequest):
    user = validate_init_data(request.initData)
    user_id = int(user.get("id", 0))

    if user_id != ADMIN_ID:
        raise HTTPException(403, "Создавать заявки может только администратор.")

    offer = request.offer

    if offer.currency not in {"Stars", "Gram"}:
        raise HTTPException(400, "Unsupported currency.")
    if offer.language not in {"ru", "en", "zh", "ar"}:
        raise HTTPException(400, "Unsupported language.")
    if offer.display not in {"GIF", "Image", "Link"}:
        raise HTTPException(400, "Unsupported NFT display type.")
    if not all(valid_nft_url(url) for url in offer.nfts):
        raise HTTPException(400, "One or more NFT links are invalid.")

    username = user.get("username")
    display_name = user.get("first_name", "Admin")

    lines = [
        "💎 NFT MARKET — новая заявка",
        f"Администратор: {display_name}" + (f" (@{username})" if username else ""),
        f"Telegram ID: {user_id}",
        f"Сумма: {offer.amount}",
        f"Валюта: {offer.currency}",
        f"Язык: {offer.language}",
        f"Вид NFT: {offer.display}",
        "",
        "NFT:"
    ]

    lines.extend(
        f"{i}. {url}" for i, url in enumerate(offer.nfts, 1)
    )
    lines += [
        "",
        "Статус: заявка получена; сделка не создана и не подтверждена."
    ]

    message = "\n".join(lines)

    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            json={
                "chat_id": ADMIN_ID,
                "text": message,
                "reply_markup": {
                    "inline_keyboard": [[
                        {"text": "✅ Принять", "callback_data": "accept"},
                        {"text": "❌ Отклонить", "callback_data": "reject"}
                    ]]
                }
            }
        )

    if response.status_code != 200 or not response.json().get("ok"):
        raise HTTPException(502, "Не удалось отправить сообщение боту.")

    return {
        "ok": True,
        "message": "Заявка отправлена администратору. Сделка ещё не создана."
    }
