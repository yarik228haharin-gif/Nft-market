NFT Market backend + updated frontend

1. Deploy this folder as a Python web service on Render.
2. Set environment variables:
   BOT_TOKEN = token from BotFather (keep secret)
   ADMIN_ID = your numeric Telegram user ID
   WEBAPP_URL = https://yarik228haharin-gif.github.io
3. After deployment, open /health and check {"status":"ok"}.
4. Copy the Render service URL and replace API_URL in app.js.
5. Upload updated app.js to the root of the GitHub Pages repository.

Security:
- Telegram Web App initData is validated server-side.
- Only ADMIN_ID can submit requests.
- Bot token is never placed in frontend code.

Important:
This backend forwards an offer request to the admin in Telegram. It does NOT create,
transfer, buy, sell, or confirm an NFT offer. Actual offer execution needs a supported,
authorized marketplace integration.
