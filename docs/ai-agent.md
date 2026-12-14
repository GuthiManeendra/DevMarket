# Repohaus AI support agent

The floating React widget uses the Django support API for website chat, browser
voice, and human handoff. Django retrieves published catalog/admin knowledge and
optionally matched public facts from Google Sheets through the signed Apps
Script integration in [google-sheets-support-knowledge.md](google-sheets-support-knowledge.md).
The same support answer service and knowledge context are used for WhatsApp
webhooks. OpenAI and Meta credentials remain server-side. The widget still
opens automatically after login.

The assistant uses published catalog details, published admin knowledge, and
published Google Sheet entries only. Configure actual business facts and
pricing; it must report when information is missing instead of inventing it.

Website and WhatsApp messages are stored as support conversations in Django.
Anonymous website conversations use a hashed access token; voice audio is not
stored, and a text transcript is retained only after explicit consent. Human
requests and published knowledge are manageable in Django Admin. Real provider
connectivity requires owner-provisioned OpenAI, Meta, and Google Apps Script
credentials; mocked local tests do not represent live provider verification.

## Support APIs

- `GET /api/support/health/` — readiness flags and the frontend CSRF token.
- `POST /api/support/chat/` — grounded website chat and stored conversation
  messages.
- `POST /api/support/voice/session/` — server-authorized OpenAI WebRTC SDP
  exchange.
- `POST /api/support/voice/session/end/` — ends a voice call and saves an
  opted-in transcript.
- `POST /api/support/human-handoff/` — consent-checked human support queue.
- `GET /api/support/conversations/mine/` — authenticated user's conversations.
- `GET|POST /api/whatsapp/webhook/` — Meta webhook verification and signed
  message processing.

The Apps Script URL is configured with `GOOGLE_SHEETS_API_URL`; the matching
HMAC secret is `GOOGLE_SHEETS_API_SHARED_SECRET`. Both are backend-only. Keep
Google Sheet rows unpublished unless their contents are approved for all
visitors.

## Legacy Ollama assistant endpoint

The separate legacy `/api/ai-chat/` endpoint still supports local Ollama
inference. It is not the backend used by the current support widget.

Install Ollama for Windows from [ollama.com/download](https://ollama.com/download).
For this legacy endpoint, start Ollama and pull the model:

```powershell
ollama serve
ollama pull llama3.2
```

Configure its private server URL and model only if you use `/api/ai-chat/`:

```dotenv
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2:latest
OLLAMA_TIMEOUT=180
SITE_URL=http://localhost:5173
CSRF_TRUSTED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

`OLLAMA_TIMEOUT` is the response timeout in seconds. The 180-second default
allows time for a local model's first load on slower hardware; adjust it for
your server if needed (valid range: 15-300 seconds).

Do not expose port `11434` publicly or put Ollama configuration in a `VITE_*`
variable. The prior AI Agent endpoints and inquiry documentation remain in
`backend/apps/ai_agent/` and are independent of the new support APIs.
