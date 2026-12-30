"""Database tests against TEST_DATABASE_URL.

Each database test runs inside a transaction that is rolled back at the end,
so tests leave nothing behind and do not disturb data added by fake_db.py.
"""

import os

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import sessionmaker

from api.security import strong_password
from database import database as db
from database.models import History, User
from tests import fake_db


def db_unavailable(request, reason: str):
    required = request.config.getoption("--require-db") or os.getenv(
        "CI", ""
    ).lower() in ("true", "1")
    if required:
        pytest.fail(reason, pytrace=False)
    pytest.skip(reason)


@pytest.fixture(scope="module")
def engine(request):
    try:
        url = fake_db.get_test_database_url()
    except RuntimeError as error:
        db_unavailable(request, str(error))

    engine = create_engine(url, connect_args={"connect_timeout": 3})
    try:
        with engine.connect():
            pass
    except OperationalError as error:
        engine.dispose()
        db_unavailable(
            request,
            "Test database unavailable. Run: docker compose up -d --wait db_test\n"
            f"{error}",
        )

    db.Base.metadata.create_all(engine)  # schema errors now surface as errors
    yield engine
    engine.dispose()


@pytest.fixture
def session_factory(engine, monkeypatch):
    with engine.connect() as connection:
        transaction = connection.begin()
        factory = sessionmaker(
            bind=connection,
            autoflush=False,
            join_transaction_mode="create_savepoint",
        )
        monkeypatch.setattr(db, "SessionLocal", factory)
        yield factory
        transaction.rollback()


def count(session_factory, model) -> int:
    with session_factory() as session:
        return session.scalar(select(func.count()).select_from(model))


def add_one_user(session_factory, history_rows: int = 0):
    user = fake_db.make_blueprint(users=1, max_history=0)[0]
    user.history = [f"text {i}" for i in range(history_rows)]
    fake_db.insert_blueprint(session_factory, [user])
    return user


# ---------- blueprint (no database needed) ----------


def test_blueprint_respects_limits():
    blueprint = fake_db.make_blueprint(users=30, max_history=4, seed=1)

    assert len(blueprint) == 30
    for user in blueprint:
        assert 3 <= len(user.username) <= 20
        assert len(user.history) <= 4
        assert all(user.history)  # no empty texts


def test_same_seed_same_content_but_new_usernames():
    first = fake_db.make_blueprint(seed=7)
    second = fake_db.make_blueprint(seed=7)

    def texts(blueprint):
        return [user.history for user in blueprint]

    assert texts(first) == texts(second)
    assert {u.username for u in first}.isdisjoint(u.username for u in second)


def test_fake_password_passes_the_app_rules():
    assert strong_password(fake_db.FAKE_PASSWORD)


def test_refuses_to_use_the_app_database(monkeypatch):
    url = "postgresql+psycopg2://u:p@localhost:5432/app"
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("TEST_DATABASE_URL", url)

    with pytest.raises(RuntimeError, match="same database"):
        fake_db.get_test_database_url()


# ---------- seeding ----------


def test_each_insert_adds_to_existing_data(session_factory):
    users_before = count(session_factory, User)
    rows_before = count(session_factory, History)
    first = fake_db.make_blueprint(users=3)
    second = fake_db.make_blueprint(users=2)

    fake_db.insert_blueprint(session_factory, first)
    fake_db.insert_blueprint(session_factory, second)

    expected_rows = sum(len(u.history) for u in first + second)
    assert count(session_factory, User) == users_before + 5
    assert count(session_factory, History) == rows_before + expected_rows


def test_stored_counts_match_text(session_factory):
    user = add_one_user(session_factory, history_rows=3)

    for row in db.get_history(user.username):
        assert row.word_count == 2
        assert row.character_count == len(row.raw_text)


# ---------- app database functions ----------


def test_create_and_get_user(session_factory):
    assert db.create_user("fake_new", "hash", "New User") is True

    user = db.get_user("fake_new")
    assert user.full_name == "New User"
    assert user.token_version == 0


def test_duplicate_username_is_rejected(session_factory):
    user = add_one_user(session_factory)

    assert db.create_user(user.username, "other-hash") is False
    assert db.get_user(user.username).hashed_password != "other-hash"


def test_get_unknown_user(session_factory):
    assert db.get_user("fake_nobody") is None


def test_add_history_saves_every_field(session_factory):
    db.create_user("fake_writer", "hash")

    db.add_history("one two", 2, 7, "fake_writer")

    [row] = db.get_history("fake_writer")
    assert (row.raw_text, row.word_count, row.character_count) == ("one two", 2, 7)
    assert row.username == "fake_writer"
    assert row.created_at is not None


def test_history_is_newest_first_and_limited_to_50(session_factory):
    user = add_one_user(session_factory, history_rows=55)

    texts = [row.raw_text for row in db.get_history(user.username)]

    assert texts == [f"text {i}" for i in range(54, 4, -1)]


def test_history_is_per_user(session_factory):
    alice = add_one_user(session_factory, history_rows=2)
    bob = add_one_user(session_factory)

    assert len(db.get_history(alice.username)) == 2
    assert db.get_history(bob.username) == []


def test_history_needs_an_existing_user(session_factory):
    with pytest.raises(IntegrityError):
        db.add_history("hi", 1, 2, "fake_nobody")


def test_increment_token_version(session_factory):
    user = add_one_user(session_factory)

    assert db.increment_token_version(user.username) is True
    assert db.get_user(user.username).token_version == 1
    assert db.increment_token_version("fake_nobody") is False


# ---------- API + database together ----------


def test_login_analyze_logout(session_factory, client):
    user = add_one_user(session_factory)
    credentials = {"username": user.username, "password": fake_db.FAKE_PASSWORD}

    assert client.post("/login", json=credentials).status_code == 200

    payload = {"text": "hello database", "statistic": "stats"}
    assert client.post("/analyze/text", json=payload).status_code == 200

    history = client.get("/analyze/history").json()
    assert [item["raw_text"] for item in history] == ["hello database"]

    token = client.cookies.get("access_token")
    assert client.post("/logout").status_code == 204
    old_token = {"Authorization": f"Bearer {token}"}
    assert client.get("/analyze/history", headers=old_token).status_code == 401
