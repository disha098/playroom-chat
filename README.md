# Playroom Chat

A small Flask chat app built on the existing SQLAlchemy models. It includes account registration and login, private one-to-one conversations, text messages, and game sharing.

## Run locally

From the project root, activate the existing virtual environment and start Flask:

```powershell
.\backend\venv\Scripts\Activate.ps1
$env:SECRET_KEY = "use-a-long-random-value"
python -m backend.app
```

Open <http://127.0.0.1:5000>, create an account, and search for another registered username to start a conversation. For a second account, open the app in a private browser window.

To add the starter games to the catalog, run this once from the project root:

```powershell
python -m backend.seed
```

The database is stored in `chat.db` at the project root. Install dependencies with `pip install -r requirements.txt` if needed. Set a unique `SECRET_KEY` before running outside local development.

## API

All request and response bodies use JSON. The browser session cookie authenticates API calls.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/me` | Current signed-in user, or `{"user": null}` |
| `POST` | `/api/register` | Create account with `username` and `password` |
| `POST` | `/api/login` | Sign in with `username` and `password` |
| `POST` | `/api/logout` | Sign out |
| `GET` | `/api/users?q=...` | Search other users |
| `GET` | `/api/conversations` | List the signed-in user's conversations |
| `POST` | `/api/conversations` | Start or retrieve a conversation with `user_id` |
| `GET` | `/api/conversations/<id>/messages` | Read conversation messages |
| `POST` | `/api/conversations/<id>/messages` | Send a text or game message |
| `GET` | `/api/games` | List games available to share |

Text messages use `{"message_type":"text","content":"Hello"}`. Game messages use `{"message_type":"game","game_id":1,"content":"Optional note"}`.
