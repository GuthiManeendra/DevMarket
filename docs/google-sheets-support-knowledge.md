# Google Sheets support knowledge

The website support chat and WhatsApp webhook share the same Django support
service. When configured, Django retrieves relevant **published** rows from a
private Google Sheet through the Apps Script Web App before asking OpenAI to
answer. The browser never calls Apps Script and never receives either server
secret.

## 1. Create and prepare the Sheet

1. Create a Google Apps Script project at <https://script.google.com/>.
2. Copy `integrations/google-apps-script/Code.gs` into the project.
3. Run `initializeKnowledgeSheet` once from the Apps Script editor and approve
   the requested Google Sheets permission. The script creates a private
   spreadsheet and a `Knowledge` tab, or initializes the tab in the spreadsheet
   already recorded in Script Properties. The private spreadsheet URL appears
   in the Apps Script execution log.
4. Add one public business fact per row, retaining the header row:

   | published | category | name | question | answer | description | price | contact | keywords |
   | --- | --- | --- | --- | --- | --- | --- | --- | --- |

   Use `FAQ`, `product`, `service`, `pricing`, `business`, `contact`, or another
   clear category. Add actual, approved Repohaus information only. Set
   `published` to `TRUE` only for facts that may be shared with any visitor.
   Keep private/internal details in a separate location, not in this sheet.
   The integration does not create sample company facts or prices.

The endpoint returns only published rows, with up to six ranked matches per
question. Search covers the name, question, keywords, category, answer,
description, price, and contact columns. Keep prices and currency explicit in
the cell (for example, do not rely on the AI to infer a currency).
The Web App scans at most 5,000 knowledge rows per lookup and fails explicitly
if the sheet exceeds that limit; use a dedicated retrieval system rather than
silently returning incomplete answers when the knowledge base outgrows it.

## 2. Protect and deploy the Apps Script endpoint

1. Generate a high-entropy secret locally, for example:

   ```powershell
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

2. In **Project Settings → Script Properties**, add:
   - `API_SHARED_SECRET`: the generated value.
   - `SPREADSHEET_ID`: created automatically by `initializeKnowledgeSheet`.
3. Deploy as a **Web app**, executing as the spreadsheet owner. The web app
   must accept server-side requests without a Google login; choose the
   broadest access allowed by your Workspace policy. The endpoint does not
   return sheet contents to unsigned requests: each Django request is signed
   with HMAC-SHA256, has a five-minute timestamp window, and a one-time nonce.
   Nonce consumption is serialized with an Apps Script lock to reject concurrent
   replays as well as sequential ones.
4. Copy the deployment URL ending in `/exec`. Do not put this URL or the secret
   in frontend environment variables. Redeploy after changing Apps Script code.

Apps Script Web Apps do not provide request headers to `doPost`; the signature
is therefore sent in the JSON body. The query contains no contact details or
conversation history. Only the server's latest question is sent to the
retrieval endpoint.

## 3. Configure Django

Add these values to the **backend server** environment (local root `.env` or
the staging backend's secret environment configuration):

```dotenv
GOOGLE_SHEETS_API_URL=https://script.google.com/macros/s/DEPLOYMENT_ID/exec
GOOGLE_SHEETS_API_SHARED_SECRET=the-same-random-secret-as-API_SHARED_SECRET
GOOGLE_SHEETS_API_TIMEOUT=12
```

`GOOGLE_SHEETS_API_URL` must be an HTTPS `script.google.com/macros/s/.../exec`
URL. Do not commit the real deployment URL or secret. `.env.example` contains
blank placeholders only.

The server validates the Apps Script response, limits returned fields and
length, and passes retrieved rows to the same grounded OpenAI context used by
website chat, WhatsApp, and voice. If Sheets is not configured, existing
published Django catalog and admin knowledge remain available. If it is
configured but unreachable or returns invalid data, the support API reports an
unavailable state instead of asking the model to guess from a failed lookup.
`GET /api/support/health/` reports whether the Sheets integration is configured
without exposing its URL or secret.

## 4. Local validation

From the repository root, install/use the project's existing backend
environment and run:

```powershell
Set-Location backend
python manage.py check
python manage.py test apps.support
```

The automated tests mock both Apps Script and OpenAI and verify request signing,
response sanitization, and grounding. They do not prove that a real Google
spreadsheet, OpenAI account, or WhatsApp Business account is configured.

For an end-to-end check, configure a **staging** deployment with a published
test-safe row, ask the website assistant a question that matches it, then send
the same question to the verified WhatsApp number. Confirm both answer from
that row, and ask an unrelated question to confirm the assistant reports
unknown information instead of inventing it. Never test with confidential
sheet rows.

## 5. Staging and provider limitations

The current [Render Blueprint](../render.yaml) declares one backend service,
not a separate staging service, and the repository's deployment workflow
targets the `Production` branch. Do not add test credentials to that existing
service. In Render, create/select a **separate staging Web Service** connected
to the feature branch, with a separate staging database and staging frontend
origin. Use the same backend root directory and build/start commands as the
Blueprint. Configure secrets only on that staging service.

In the Render Dashboard, select the staging service, open **Environment**,
choose **Add Environment Variable**, and add each key below. Do not paste
secret values into chat, source control, or `render.yaml`. Choose **Save,
rebuild, and deploy** only for the staging service:

| Key | Required for |
| --- | --- |
| `GOOGLE_SHEETS_API_URL` | Apps Script Web App lookup |
| `GOOGLE_SHEETS_API_SHARED_SECRET` | Signed Apps Script requests; exact same value as its `API_SHARED_SECRET` Script Property |
| `OPENAI_API_KEY` | Website/WhatsApp answers and voice sessions |
| `OPENAI_CHAT_MODEL` | Optional; defaults to `gpt-4.1-mini` |
| `OPENAI_REALTIME_MODEL` | Optional; defaults to `gpt-live-1.1` |
| `OPENAI_API_BASE_URL` | Optional; defaults to `https://api.openai.com/v1` |
| `OPENAI_TIMEOUT` | Optional; defaults to `30` seconds |
| `GOOGLE_SHEETS_API_TIMEOUT` | Optional; defaults to `12` seconds |
| `WHATSAPP_ACCESS_TOKEN` | Outbound WhatsApp replies |
| `WHATSAPP_PHONE_NUMBER_ID` | WhatsApp Cloud API sender |
| `WHATSAPP_APP_SECRET` | Verify Meta webhook request signatures |
| `WHATSAPP_WEBHOOK_VERIFY_TOKEN` | Meta webhook subscription verification |
| `WHATSAPP_PUBLIC_NUMBER` | Widget's `wa.me` link |

Render also needs standard environment-specific values: `DJANGO_SECRET_KEY`,
`DATABASE_URL` pointing to the **staging database**, `DJANGO_ALLOWED_HOSTS`,
`SITE_URL`, `CORS_ALLOWED_ORIGINS`, and `CSRF_TRUSTED_ORIGINS`. Never share a
production database or WhatsApp sender with staging for live tests. Use Meta's
test number/recipient while validating.

Configure the Meta webhook URL as
`https://<staging-backend>/api/whatsapp/webhook/`, use the same webhook verify
token and Meta App Secret in the backend, and subscribe the WhatsApp Business
Account to `messages`. The checked-in production deployment workflow does not
deploy a staging service automatically; deploy it only through the staging
service's Render dashboard. Do not push this feature branch to the production
`Production` branch or trigger the production Vercel workflow.

The repository cannot provision a Google Sheet or deploy a Web App into your
Google account. Complete the owner-authorized steps above and supply the
staging-only environment values before claiming live provider connectivity.
