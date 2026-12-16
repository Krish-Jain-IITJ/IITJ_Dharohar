# IITJ Dharohar

A club dashboard for IIT Jodhpur, in the style of Google Classroom. Each club has a card and a popup with its latest updates, community chat and a private feedback ticket system. A **FoundX** board lists lost and found items. Updates and FoundX items are read automatically from an IITJ mailbox.

- **Frontend:** React 18 + Vite 5 (`src/`)
- **Backend:** Django 5.2 + Django REST Framework, SQLite (`backend/`)
- **Not deployed yet.** Everything below runs locally.

## Pick up where you left off

Open **two** terminals.

**Terminal 1: backend** (from the repo root)

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python manage.py runserver
```

**Terminal 2: frontend** (from the repo root)

```powershell
npm run dev
```

Open the address Vite prints (usually http://localhost:5173). Vite forwards `/api` and `/admin` to Django on port 8000 (see `vite.config.js`).

Django admin: http://localhost:8000/admin/

## First-time setup (new machine)

Needs Python 3.10+ and Node 18+.

```powershell
# frontend
npm install

# backend
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env        # then fill in the values (see below)
python manage.py migrate
python manage.py createsuperuser
```

Always use `python -m pip`, not plain `pip`. Plain `pip` can install into the wrong Python.

## Settings file: `backend/.env`

Copy `backend/.env.example` to `backend/.env` (exactly that name) and fill it in. **Never commit it.** Restart Django after changing it.

| Key | Used for |
|---|---|
| `ZULIP_SITE`, `ZULIP_EMAIL`, `ZULIP_API_KEY` | Community chat |
| `GIPHY_API_KEY` | GIF picker in chat |
| `GROQ_API_KEY`, `GROQ_MODEL` | Summaries for Latest updates. Pick a text model listed in your Groq console. |
| `IMAP_HOST`, `IMAP_PORT`, `IMAP_USER`, `IMAP_PASSWORD`, `IMAP_FOLDER` | The mailbox updates and FoundX come from. Use an App Password. |
| `FOUNDX_SENDER` | Optional. Defaults to `lost_found@iitj.ac.in` |

## Backend apps (`backend/`)

| App | What it does |
|---|---|
| `clubs` | Club and Membership (role: member or admin) |
| `chat` | Zulip community chat proxy, GIF picker, uploads |
| `tickets` | Private feedback tickets per club, replies, attachments, canned responses |
| `rag` | Email -> Latest updates (filters, Groq summaries, backfill and sync commands) |
| `foundx` | Lost and found items from email, with public responses |

## Latest updates from email

How it works: the backend reads the mailbox over IMAP (read-only), filters by sender, summarises with Groq and saves an update per club. Mail is matched to a club by its **Club mail rule** in Django admin.

**One-time setup per club** (Django admin)

1. **Clubs**: the slug must match the frontend (`robotics`, `ignus`, `prometeo`, `tedx`, `raid`, `devlup`, `swc`, `gymkhana`).
2. **Club mail rules** > Add: official sender addresses (`@iitj.ac.in` only), optional subject keywords, and **Auto publish** (leave off to review drafts first).

**Commands** (run in `backend`, venv active)

```powershell
# preview only: reads headers, changes nothing
python manage.py backfill_emails --days 30 --dry-run

# real import of the last 30 days (repeat until it prints examined=0)
python manage.py backfill_emails --days 30 --max-summaries 10

# retry mails that failed (for example after fixing GROQ_MODEL)
python manage.py backfill_emails --days 30 --max-summaries 10 --retry-failed

# new mail only (run every 10 minutes in production)
python manage.py sync_emails
python manage.py sync_emails --loop 600       # keeps running, every 10 minutes
```

Good to know:

- Every mail is logged in **Email logs** (admin), so reruns never duplicate and a stopped run resumes.
- `examined=0` after a backfill is normal: everything was already handled.
- To replay mail that was skipped earlier: delete rows from **Email logs** (admin or shell).
- `rag/filters.py` has `ALLOWED_DOMAIN`. It must be `"iitj.ac.in"` (no `@`). Do not leave a test value in.
- The Mail state page in admin shows `last_run_at` and `last_error`.

## FoundX (lost and found)

- Header button **FoundX** opens the board.
- Mail from `lost_found@iitj.ac.in` becomes an item: subject = title, body = description, largest photo = image. No Groq call.
- A subject containing "lost" (and not "found") is a **Lost** post; anything else is **Found**.
- Logged-in users can respond once per item (**This is mine** / **I found this**). Responder names are public; emails are only visible to staff in admin > Claims.
- Staff (`is_staff`) can mark items returned.
- Photos are stored in `backend/private_media/foundx/` and served through the API.

## Tests

```powershell
cd backend
python manage.py test foundx rag tickets      # 62 tests
```

The `invalid pdf header` and `EOF marker not found` lines are expected (a test feeds in a fake PDF).

## Frontend notes

- Welcome flashcard (10 hard-coded updates): `src/components/MainUpdates.jsx`, data in `src/data/mainUpdates.js`. It opens once after sign-in.
- Club slugs shared by the card and the popup: `src/data/clubSlugs.js`.
- Sign-in (`src/pages/Login.jsx`) is a **demo**. It does not create a Django session. Chat, tickets, FoundX responses and admin tools need a real Django login (http://localhost:8000/admin/login/).
- Class data and banners: `src/data/classes.js`. Changes made in the UI are stored in browser `localStorage` (`iitj_dharohar_classes_v1`).
- Images live in `public/images/`.

Build for production: `npm run build`.

## Where things stand / next steps

- [ ] Real login (Django users, Google sign-in limited to `@iitj.ac.in`)
- [ ] Production settings: `DEBUG=False`, a new `SECRET_KEY`, `ALLOWED_HOSTS`, HTTPS
- [ ] Deployment, a persistent disk for the database and uploads, and a scheduler for `sync_emails`
- [ ] Chatbot ("Ask a question"): needs embeddings and a vector store (Pinecone or FAISS). Not built yet.
- [ ] Mobile app (React Native in a separate repo, talking to this API). Needs token login on the backend and a deployed server.

## Security reminders

- `backend/.env`, `backend/db.sqlite3`, `backend/private_media/` are git-ignored. Keep it that way.
- If a key was ever committed or pasted somewhere public, regenerate it.
- The mail filters only accept `@iitj.ac.in` senders that a club lists explicitly. Student-ID style addresses are blocked unless listed.
