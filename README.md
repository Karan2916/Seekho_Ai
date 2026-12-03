# MathMind

MathMind is a personalized mathematics tutoring app. Students create individual accounts, upload handwritten work or enter mathematical expressions, inspect the first incorrect transformation, and practise with a persistent Socratic tutor.

## Features

- Username/email sign-in and account creation with unique usernames and email addresses.
- Scrypt password hashing; plaintext passwords are never stored.
- Account-scoped SQLite practice history, uploaded images, tutor turns, and learning profiles.
- Azure AI Foundry GPT-4.1 handwriting analysis and contextual Socratic tutoring through the OpenAI-compatible Responses API.
- Optional Azure Document Intelligence OCR.
- LangGraph vision workflow and deterministic SymPy validation.
- Separates worksheet instructions from math content; checks equations and expression-only work, including radicals, powers, negative values, nested brackets, and fractions. Unclear handwriting is sent for student confirmation rather than labelled wrong.
- Evidence-based tutoring preferences, updated from practice outcomes and student feedback.
- Explicit post-tutoring actions: generate and save a validated same-concept practice question, or continue with a different explanation; natural-language requests are routed to those actions.

## Run locally

From the project directory in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The SQLite database is created at `data/mathmind.sqlite3` on first launch. Set `MATHMIND_DB_PATH` in `.env` to choose another local path. The `data/` directory is ignored by Git.

## Configure Azure image analysis

Set the endpoint, key, and deployment identifier supplied by your Azure AI Foundry deployment in `.env`:

```dotenv
AZURE_AI_ENDPOINT=https://<your-resource-or-project>/openai/v1/
AZURE_AI_API_KEY=<your-secret-key>
AZURE_AI_MODEL_DEPLOYMENT=gpt-4.1
```

The Azure SDK sends the selected deployment as the Responses API `model`. Uploaded JPEG/PNG bytes are base64-encoded into `input_image` data URLs. The same configured deployment generates contextual tutor turns and progressive hints from the stored question, reconstructed work, diagnosis, conversation, current progress stage, and learning preferences supported by repeated student feedback. Credentials are read server-side from environment variables and are not written to practice records. If Azure variables are not configured, typed equation analysis remains available, while image analysis and GPT tutoring report their configuration error.

OCR is optional. Configure `AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT` and `AZURE_DOCUMENT_INTELLIGENCE_KEY` to enable it. OCR text is fallible context; deterministic mathematical validation remains separate.

## Persistence model

SQLite is used through the `StudentStore` repository in `services/student_store.py`. The schema is relational and keyed by user ID to allow a later PostgreSQL repository implementation:

- `students`: account ID, unique case-insensitive username/email, scrypt hash, creation time.
- `student_profiles`: grade, aggregate question/mistake/correction/hint counts, topic and misconception counts, understanding totals, and preference evidence.
- `practice_sessions`: owning user ID, question, original image BLOB and MIME type, reconstructed steps, analysis, tutoring outcome, hint counts, student feedback, and tutor state.
- `tutor_events`: account- and practice-linked student/tutor messages.

Every history/profile query is scoped by the authenticated user ID. SQLite foreign keys enforce ownership relationships; practice lookup and update methods require both the user ID and practice ID. Each Streamlit session retains its authenticated user ID across reruns and verifies that the account still exists. Sign out clears the session state. Each account's records persist when the app restarts.

Preferences are not assigned from one interaction. Hint outcomes are counted only for sessions with a student response. For worked examples, visual explanations, and simpler language, the student rates what helped after tutoring; the app waits for repeated feedback before describing an approach as a preference or adapting future hints.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Tests cover password storage and authentication, validation and uniqueness, persistence across store restart, account isolation, image retention, tutoring feedback aggregation and progression, the LangGraph workflow, JPEG/PNG vision payload construction, and mocked contextual GPT tutor requests. Azure integration tests mock the request and do not establish live deployment availability.

## Current limitations

- Forgot-password recovery is not offered; a safe recovery flow requires a verified email delivery channel.
- SQLite is suitable for local development and a single app process, not a horizontally scaled production deployment. PostgreSQL, migrations, backup/retention policy, and operational monitoring are future work.
- Student state persists in the current Streamlit session; multi-device remembered login requires a production-grade identity/session service.
- SQLite stores uploaded image bytes locally without application-level encryption. Restrict filesystem access and configure backups/retention appropriately before storing real student work.
- Live Azure calls require valid deployment credentials, network access, and Azure service availability.
- Deterministic validation uses a restricted safe math syntax and supports single-variable equations plus scalar expression equivalence. Unsupported transformations remain uncertain for tutor/student review; student text is parsed through an AST whitelist and is never passed to Python `eval()`.
