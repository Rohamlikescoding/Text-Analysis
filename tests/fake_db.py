"""Add random fake data to the TEST database. Every run adds more.

uv run python -m tests.fake_db
uv run python -m tests.fake_db --users 20 --max-history 10
"""

import argparse
import os
import random
import uuid
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from api.security import hash_password
from database import database as db
from utils.text_analysis_utils import calc_words

FAKE_PASSWORD = "Fake@123"

FIRST_NAMES = ["Ada", "Alan", "Grace", "Linus", "Sara", "Omid", "Mina", "Noor"]
LAST_NAMES = ["Lovelace", "Turing", "Hopper", "Karimi", "de Vries", "O'Brien"]
WORDS = [
    "data",
    "text",
    "python",
    "test",
    "river",
    "cloud",
    "don't",
    "green",
    "analysis",
    "quick",
    "3.14",
    "café",
    "naïve",
    "سلام",
    "hello",
    "world",
]
PUNCTUATION = [".", "!", "?", "...", ","]


@dataclass
class UserBlueprint:
    username: str
    full_name: str | None
    history: list[str]  


def random_text(rng: random.Random) -> str:
    lines = []
    for _ in range(rng.randint(1, 4)):
        words = rng.choices(WORDS, k=rng.randint(1, 15))
        lines.append(" ".join(words) + rng.choice(PUNCTUATION))
    return "\n".join(lines)


def random_user(rng: random.Random, max_history: int = 5) -> UserBlueprint:
    full_name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
    return UserBlueprint(
        username=f"fake_{uuid.uuid4().hex[:12]}",
        full_name=rng.choice([full_name, None]),
        history=[random_text(rng) for _ in range(rng.randint(0, max_history))],
    )


def make_blueprint(
    users: int = 5, max_history: int = 5, seed: int | None = None
) -> list[UserBlueprint]:
    """Describe the data to create. Does not touch the database."""
    rng = random.Random(seed)
    return [random_user(rng, max_history) for _ in range(users)]


def insert_blueprint(session_factory, blueprint: list[UserBlueprint]) -> None:
    """Save a blueprint using the app's own database functions."""
    hashed = hash_password(FAKE_PASSWORD)
    original = db.SessionLocal
    db.SessionLocal = session_factory
    try:
        for user in blueprint:
            if not db.create_user(user.username, hashed, user.full_name):
                raise RuntimeError(f"could not create user {user.username}")
            for text in user.history:
                db.add_history(text, calc_words(text), len(text), user.username)
    finally:
        db.SessionLocal = original


def get_test_database_url() -> str:
    test_url = os.environ.get("TEST_DATABASE_URL")
    if not test_url:
        raise RuntimeError("TEST_DATABASE_URL not set, add it to your .env file")

    def target(url):
        parsed = make_url(url)
        return parsed.host, parsed.port or 5432, parsed.database

    app_url = os.environ.get("DATABASE_URL")
    if app_url and target(app_url) == target(test_url):
        raise RuntimeError(
            "TEST_DATABASE_URL points to the same database as DATABASE_URL"
        )
    return test_url


def main() -> None:
    parser = argparse.ArgumentParser(description="Add fake data to the test database")
    parser.add_argument("--users", type=int, default=5)
    parser.add_argument("--max-history", type=int, default=5)
    parser.add_argument("--seed", type=int, help="repeat the same random content")
    args = parser.parse_args()

    engine = create_engine(get_test_database_url())
    db.Base.metadata.create_all(engine)

    blueprint = make_blueprint(args.users, args.max_history, args.seed)
    insert_blueprint(sessionmaker(bind=engine), blueprint)
    engine.dispose()

    rows = sum(len(user.history) for user in blueprint)
    print(f"Added {len(blueprint)} users and {rows} history rows.")
    if blueprint:
        print(f"Try logging in as {blueprint[0].username} / {FAKE_PASSWORD}")


if __name__ == "__main__":
    main()
