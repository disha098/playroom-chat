# 🎮 Playroom Chat

A lightweight web-based chat application built using **Python Flask** and **SQLAlchemy**, allowing users to connect through private conversations, exchange messages, and share games.

## ✨ Features

- **User Authentication:** Register and log in securely.
- **User Search:** Find other registered users by username.
- **Private Messaging:** Start one-to-one conversations.
- **Text Messaging:** Send and receive text messages.
- **Game Sharing:** Share games directly within conversations.
- **Game Catalog:** Browse available games.
- **Session Management:** Maintain authenticated browser sessions.

## 🛠️ Technology Stack

- **Backend:** Python, Flask
- **Database ORM:** SQLAlchemy
- **Database:** SQLite
- **Frontend:** HTML, CSS, JavaScript
- **Authentication:** Password hashing and Flask sessions
- **API:** REST-style JSON endpoints

## 📁 Project Structure

```text
Playroom-Chat/
│
├── backend/
│   ├── app.py
│   ├── models.py
│   └── seed.py
│
├── requirements.txt
├── chat.db
└── README.md
```

## 🚀 Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/YOUR-USERNAME/playroom-chat.git
cd playroom-chat
```

### 2. Activate the virtual environment

```powershell
.\backend\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure the secret key

```powershell
$env:SECRET_KEY = "your-long-random-secret-key"
```

### 5. Seed the game catalog

```bash
python -m backend.seed
```

### 6. Run the application

```bash
python -m backend.app
```

Open your browser and visit:

`http://127.0.0.1:5000`

Create an account, search for another registered user, and start chatting!

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/me` | Get current user |
| POST | `/api/register` | Register a new user |
| POST | `/api/login` | Authenticate user |
| POST | `/api/logout` | Log out |
| GET | `/api/users?q=...` | Search users |
| GET | `/api/conversations` | List conversations |
| POST | `/api/conversations` | Create or retrieve conversation |
| GET | `/api/conversations/<id>/messages` | Fetch messages |
| POST | `/api/conversations/<id>/messages` | Send messages |
| GET | `/api/games` | Get available games |

## 🔐 Security

- Passwords are stored using password hashing.
- Authenticated API requests use browser sessions.
- Configure a unique secret key before deployment.
- Keep sensitive configuration and credentials out of version control.

## 📌 Future Improvements

- Real-time messaging using WebSockets.
- Group conversations.
- Image and file sharing.
- Online/offline user indicators.
- Notifications for incoming messages.

## 👨‍💻 Author

Developed as a Python Flask web application project.

---

**Playroom Chat – Connect, Chat & Play!**
