from .app import app
from .models import Game, db


GAMES = [
    {
        "name": "Word Garden",
        "description": "Take turns finding words and growing your garden.",
    },
    {
        "name": "Tiny Trivia",
        "description": "A quick round of friendly general-knowledge questions.",
    },
    {
        "name": "Pixel Pairs",
        "description": "A cozy little memory-matching challenge.",
    },
]


def seed_games():
    with app.app_context():
        for game_data in GAMES:
            game = Game.query.filter_by(name=game_data["name"]).first()
            if game is None:
                db.session.add(Game(**game_data))
        db.session.commit()
        print(f"Game catalog ready ({Game.query.count()} games).")


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    seed_games()