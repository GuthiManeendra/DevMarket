# Website AI assistant

The floating Repohaus assistant runs inside the React app. Chat messages go to
Django and then to a configurable OpenAI-compatible chat-completions API; the
provider key is never sent to the browser. The assistant receives only currently
published project and portfolio catalog entries. Inquiries are stored in the
Django database only after the visitor completes the inquiry form and gives
consent. Chat transcripts are kept in widget memory and are not saved by this
app.

## Configure the AI provider

Add these values to the repository root `.env` file and restart Django:

```dotenv
AI_AGENT_API_KEY=your-provider-api-key
AI_AGENT_API_URL=https://api.openai.com/v1/chat/completions
AI_AGENT_MODEL=gpt-4o-mini
```

The URL and model can be changed to another OpenAI-compatible provider. Do not
add the API key to any `VITE_*` frontend variable.

## Apply database migration

```powershell
cd backend
python manage.py migrate
```

Submitted inquiries are reviewed in Django Admin under **AI assistant leads**.
The anonymous chat endpoint is limited to 20 requests per hour per client IP;
lead submissions are limited to 5 per hour. Adjust the `ai_chat` and `ai_lead`
rates in `backend/config/settings.py` to tune them.

## Endpoints

- `POST /api/assistant/chat/` accepts up to 16 recent `{role, content}` messages.
- `POST /api/assistant/leads/` validates consent and saves the structured
  project, purchase, or portfolio inquiry.

The widget warns visitors not to share passwords or payment details and
discloses that chat messages are processed by the configured AI provider. The
system prompt and company behavior rules live in
`backend/apps/ai_agent/prompts.py`.
