import os
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path

from flask import Flask, g, jsonify, render_template, request, session
from sqlalchemy import or_
from werkzeug.security import check_password_hash, generate_password_hash

from .models import Conversation, Game, Message, User, db


def create_app(test_config=None):
    app = Flask(__name__)
    database_path = Path(__file__).resolve().parent.parent / "chat.db"
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "change-this-development-secret"),
        SQLALCHEMY_DATABASE_URI=f"sqlite:///{database_path.as_posix()}",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)

    @app.before_request
    def load_current_user():
        user_id = session.get("user_id")
        g.current_user = db.session.get(User, user_id) if user_id else None
        if user_id and g.current_user is None:
            session.clear()

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.current_user is None:
                return jsonify(error="Please log in to continue."), 401
            return view(*args, **kwargs)

        return wrapped

    def request_data():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return None, (jsonify(error="A JSON object is required."), 400)
        return data, None

    def serialize_user(user):
        return {"id": user.id, "username": user.username}

    def serialize_message(message):
        game = db.session.get(Game, message.game_id) if message.game_id else None
        return {
            "id": message.id,
            "conversation_id": message.conversation_id,
            "sender_id": message.sender_id,
            "sender_username": db.session.get(User, message.sender_id).username,
            "message_type": message.message_type,
            "content": message.content,
            "game": (
                {
                    "id": game.id,
                    "name": game.name,
                    "description": game.description,
                    "image_url": game.image_url,
                }
                if game
                else None
            ),
            "created_at": message.created_at.isoformat() if message.created_at else None,
        }

    def conversation_for_user(conversation_id):
        return Conversation.query.filter(
            Conversation.id == conversation_id,
            or_(
                Conversation.user1_id == g.current_user.id,
                Conversation.user2_id == g.current_user.id,
            ),
        ).first()

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/me")
    def get_me():
        if g.current_user is None:
            return jsonify(user=None)
        return jsonify(user=serialize_user(g.current_user))

    @app.post("/api/register")
    def register():
        data, error = request_data()
        if error:
            return error

        username = data.get("username")
        password = data.get("password")
        if not isinstance(username, str) or not isinstance(password, str):
            return jsonify(error="Username and password are required."), 400
        username = username.strip()
        if not 3 <= len(username) <= 80:
            return jsonify(error="Username must be between 3 and 80 characters."), 400
        if len(password) < 8:
            return jsonify(error="Password must be at least 8 characters."), 400
        if User.query.filter(db.func.lower(User.username) == username.lower()).first():
            return jsonify(error="That username is already taken."), 409

        user = User(username=username, password_hash=generate_password_hash(password))
        db.session.add(user)
        db.session.commit()
        session.clear()
        session["user_id"] = user.id
        return jsonify(user=serialize_user(user)), 201

    @app.post("/api/login")
    def login():
        data, error = request_data()
        if error:
            return error
        username = data.get("username")
        password = data.get("password")
        if not isinstance(username, str) or not isinstance(password, str):
            return jsonify(error="Username and password are required."), 400

        user = User.query.filter(db.func.lower(User.username) == username.strip().lower()).first()
        if user is None or not check_password_hash(user.password_hash, password):
            return jsonify(error="Incorrect username or password."), 401

        session.clear()
        session["user_id"] = user.id
        return jsonify(user=serialize_user(user))

    @app.post("/api/logout")
    def logout():
        session.clear()
        return jsonify(message="Logged out.")

    @app.get("/api/users")
    @login_required
    def get_users():
        query = request.args.get("q", "").strip()
        users_query = User.query.filter(User.id != g.current_user.id)
        if query:
            users_query = users_query.filter(User.username.ilike(f"%{query}%"))
        users = users_query.order_by(User.username).limit(30).all()
        return jsonify(users=[serialize_user(user) for user in users])

    @app.get("/api/conversations")
    @login_required
    def get_conversations():
        conversations = Conversation.query.filter(
            or_(
                Conversation.user1_id == g.current_user.id,
                Conversation.user2_id == g.current_user.id,
            )
        ).order_by(Conversation.created_at.desc(), Conversation.id.desc()).all()

        results = []
        for conversation in conversations:
            other_user_id = (
                conversation.user2_id
                if conversation.user1_id == g.current_user.id
                else conversation.user1_id
            )
            latest_message = (
                Message.query.filter_by(conversation_id=conversation.id)
                .order_by(Message.created_at.desc(), Message.id.desc())
                .first()
            )
            results.append(
                {
                    "id": conversation.id,
                    "user": serialize_user(db.session.get(User, other_user_id)),
                    "latest_message": (
                        serialize_message(latest_message) if latest_message else None
                    ),
                }
            )
        return jsonify(conversations=results)

    @app.post("/api/conversations")
    @login_required
    def create_conversation():
        data, error = request_data()
        if error:
            return error
        user_id = data.get("user_id")
        if not isinstance(user_id, int) or isinstance(user_id, bool):
            return jsonify(error="A valid user_id is required."), 400
        if user_id == g.current_user.id:
            return jsonify(error="You cannot start a conversation with yourself."), 400

        other_user = db.session.get(User, user_id)
        if other_user is None:
            return jsonify(error="User not found."), 404

        first_id, second_id = sorted((g.current_user.id, other_user.id))
        conversation = Conversation.query.filter_by(
            user1_id=first_id, user2_id=second_id
        ).first()
        if conversation is None:
            conversation = Conversation(user1_id=first_id, user2_id=second_id)
            db.session.add(conversation)
            db.session.commit()
        return (
            jsonify(
                conversation={
                    "id": conversation.id,
                    "user": serialize_user(other_user),
                    "latest_message": None,
                }
            ),
            201,
        )

    @app.get("/api/conversations/<int:conversation_id>/messages")
    @login_required
    def get_messages(conversation_id):
        conversation = conversation_for_user(conversation_id)
        if conversation is None:
            return jsonify(error="Conversation not found."), 404
        messages = (
            Message.query.filter_by(conversation_id=conversation.id)
            .order_by(Message.created_at.desc(), Message.id.desc())
            .limit(200)
            .all()
        )
        messages.reverse()
        return jsonify(messages=[serialize_message(message) for message in messages])

    @app.post("/api/conversations/<int:conversation_id>/messages")
    @login_required
    def send_message(conversation_id):
        conversation = conversation_for_user(conversation_id)
        if conversation is None:
            return jsonify(error="Conversation not found."), 404
        data, error = request_data()
        if error:
            return error

        message_type = data.get("message_type", "text")
        content = data.get("content", "")
        if message_type not in ("text", "game"):
            return jsonify(error="message_type must be 'text' or 'game'."), 400
        if not isinstance(content, str) or len(content) > 5000:
            return jsonify(error="Message content must be 5000 characters or fewer."), 400

        game_id = None
        if message_type == "text":
            content = content.strip()
            if not content:
                return jsonify(error="Message content cannot be empty."), 400
        else:
            game_id = data.get("game_id")
            if not isinstance(game_id, int) or isinstance(game_id, bool):
                return jsonify(error="A valid game_id is required for game messages."), 400
            if db.session.get(Game, game_id) is None:
                return jsonify(error="Game not found."), 404
            content = content.strip() or None

        message = Message(
            conversation_id=conversation.id,
            sender_id=g.current_user.id,
            message_type=message_type,
            content=content,
            game_id=game_id,
            created_at=datetime.now(timezone.utc).replace(tzinfo=None),
        )
        db.session.add(message)
        db.session.commit()
        return jsonify(message=serialize_message(message)), 201

    @app.get("/api/games")
    @login_required
    def get_games():
        games = Game.query.order_by(Game.name).all()
        return jsonify(
            games=[
                {
                    "id": game.id,
                    "name": game.name,
                    "description": game.description,
                    "image_url": game.image_url,
                }
                for game in games
            ]
        )

    return app


app = create_app()


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
