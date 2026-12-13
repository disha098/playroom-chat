import unittest

from backend.app import create_app
from backend.models import Game, User, db


class ChatApiTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-secret",
                "SQLALCHEMY_DATABASE_URI": "sqlite://",
            }
        )
        with self.app.app_context():
            db.create_all()
        self.alice = self.app.test_client()
        self.bob = self.app.test_client()
        self.alice_id = self.register(self.alice, "alice", "alice-password")["id"]
        self.bob_id = self.register(self.bob, "bob", "bob-password")["id"]

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def register(self, client, username, password):
        response = client.post(
            "/api/register",
            json={"username": username, "password": password},
        )
        self.assertEqual(response.status_code, 201)
        return response.json["user"]

    def create_conversation(self):
        response = self.alice.post("/api/conversations", json={"user_id": self.bob_id})
        self.assertEqual(response.status_code, 201)
        return response.json["conversation"]["id"]

    def test_registration_login_and_private_text_conversation(self):
        self.assertNotIn("password_hash", self.alice.get("/api/me").json["user"])
        conversation_id = self.create_conversation()

        duplicate = self.bob.post("/api/conversations", json={"user_id": self.alice_id})
        self.assertEqual(duplicate.status_code, 201)
        self.assertEqual(duplicate.json["conversation"]["id"], conversation_id)

        sent = self.alice.post(
            f"/api/conversations/{conversation_id}/messages",
            json={"content": "  Hello!  "},
        )
        self.assertEqual(sent.status_code, 201)
        self.assertEqual(sent.json["message"]["content"], "Hello!")
        messages = self.bob.get(
            f"/api/conversations/{conversation_id}/messages"
        ).json["messages"]
        self.assertEqual(messages[0]["sender_username"], "alice")
        self.assertEqual(messages[0]["content"], "Hello!")

        self.alice.post("/api/logout")
        login = self.alice.post(
            "/api/login",
            json={"username": "ALICE", "password": "alice-password"},
        )
        self.assertEqual(login.status_code, 200)

    def test_message_validation_and_conversation_privacy(self):
        conversation_id = self.create_conversation()
        empty_message = self.alice.post(
            f"/api/conversations/{conversation_id}/messages",
            json={"content": "  "},
        )
        self.assertEqual(empty_message.status_code, 400)

        outsider = self.app.test_client()
        self.register(outsider, "outsider", "outsider-password")
        response = outsider.get(f"/api/conversations/{conversation_id}/messages")
        self.assertEqual(response.status_code, 404)

    def test_game_messages_include_game_details(self):
        conversation_id = self.create_conversation()
        with self.app.app_context():
            game = Game(name="Tiny Trivia", description="A quick quiz.")
            db.session.add(game)
            db.session.commit()
            game_id = game.id

        response = self.alice.post(
            f"/api/conversations/{conversation_id}/messages",
            json={"message_type": "game", "game_id": game_id},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json["message"]["game"]["name"], "Tiny Trivia")
        self.assertEqual(
            self.bob.get("/api/games").json["games"][0]["description"],
            "A quick quiz.",
        )


if __name__ == "__main__":
    unittest.main()
