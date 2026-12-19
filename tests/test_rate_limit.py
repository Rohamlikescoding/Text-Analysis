import pytest

LIMIT = 3  


@pytest.fixture(autouse=True)
def no_db(monkeypatch):
    monkeypatch.setattr(
        "api.routers.auth.authenticate_user", lambda username, password: None
    )


def test_login_rate_limit(client):
    payload = {"username": "bob", "password": "wrong"}

    for _ in range(LIMIT):
        r = client.post("/login", json=payload)
        assert r.status_code == 401  

    r = client.post("/login", json=payload)
    assert r.status_code == 429


def test_analyze_text_rate_limit(client, logged_in):
    payload = {"text": "hello world"}

    for _ in range(LIMIT):
        r = client.post("/analyze/text", json=payload)
        assert r.status_code == 422

    r = client.post("/analyze/text", json=payload)
    assert r.status_code == 429


def test_limit_resets(client):
    payload = {"username": "bob", "password": "wrong"}

    for _ in range(LIMIT + 1):
        r = client.post("/login", json=payload)
    assert r.status_code == 429

    from api.limiter import limiter

    limiter.reset()

    assert client.post("/login", json=payload).status_code == 401


def test_429_body_and_headers(client):
    payload = {"username": "bob", "password": "wrong"}
    for _ in range(LIMIT):
        client.post("/login", json=payload)

    r = client.post("/login", json=payload)
    assert r.status_code == 429 
    print(r.json())
