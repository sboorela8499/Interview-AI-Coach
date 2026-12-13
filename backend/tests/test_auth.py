import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from app.auth.google import GoogleVerifier
from app.auth.routes import get_verifier
from app.auth.tokens import User, issue_session
from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.main import app
from app.negotiation.repository import NegotiationRepository
from app.negotiation.routes import get_repository

SECRET = "s" * 40
ON = Settings(groq_api_key="test", database_path=":memory:", auth_enabled=True,
              postgres_enabled=False, google_client_id="app-id", session_secret=SECRET)


class FakeGoogle:
    def verify(self, credential):
        return User(f"google:{credential}", credential.title(), f"{credential}@example.com")


@pytest.fixture
def api(client):
    repository = NegotiationRepository(":memory:")
    app.dependency_overrides[get_repository] = lambda: repository
    app.dependency_overrides[get_verifier] = lambda: FakeGoogle()
    return client


def turn_on():
    app.dependency_overrides[get_settings] = lambda: ON


def sign_in(api, who="asha", anonymous_id=None):
    r = api.post("/api/v1/auth/google", json={"credential": who, "anonymous_id": anonymous_id})
    assert r.status_code == 200, r.json()
    return {"Authorization": f"Bearer {r.json()['token']}"}


def test_with_sign_in_off_nothing_changes(api):
    assert api.get("/api/v1/auth/config").json() == {"enabled": False, "google_client_id": ""}
    assert api.get("/api/v1/sessions").status_code == 200
    assert api.post("/api/v1/auth/google", json={"credential": "x"}).status_code == 404


@pytest.mark.parametrize("method,path", [
    ("get", "/sessions"), ("get", "/stats"), ("get", "/bookmarks"), ("get", "/questions"),
    ("get", "/interviews/x"), ("get", "/negotiations/x"), ("post", "/interviews/x/report"),
])
def test_data_routes_need_sign_in(api, method, path):
    turn_on()
    r = getattr(api, method)("/api/v1" + path)
    assert r.status_code == 401 and r.json()["error"]["code"] == "sign_in_required"


def test_expired_and_forged_sessions_are_refused(api):
    turn_on()
    user = User("google:1", "A", "a@example.com")
    for token in (issue_session(user, SECRET, -1), issue_session(user, "x" * 40, 1), "junk"):
        assert api.get("/api/v1/sessions", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_each_user_keeps_their_own_progress(api):
    turn_on()
    asha, ben = sign_in(api, "asha"), sign_in(api, "ben")
    sid = api.post("/api/v1/interviews", json={"topic": "SQL", "difficulty": "Easy"}, headers=asha).json()["session_id"]
    api.post(f"/api/v1/interviews/{sid}/answers", json={"choice": 0}, headers=asha)
    # A new sign-in (another device) sees the same progress.
    again = sign_in(api, "asha")
    assert api.get("/api/v1/stats", headers=again).json()["questions_answered"] == 1
    assert api.get("/api/v1/sessions", headers=ben).json() == []
    assert api.get(f"/api/v1/interviews/{sid}", headers=ben).status_code == 404
    assert api.get("/api/v1/auth/me", headers=asha).json()["email"] == "asha@example.com"


def test_earlier_anonymous_history_moves_to_the_account(api):
    anonymous = api.headers["X-Client-Id"]
    api.post("/api/v1/interviews", json={"topic": "SQL", "difficulty": "Easy"})
    q = api.get("/api/v1/questions").json()[0]
    api.post("/api/v1/bookmarks", json=q)
    n = api.post("/api/v1/negotiations", json={"scenario": "raise", "role": "Dev", "currency": "USD",
                                               "current_salary": 1, "target_salary": 2}).json()
    turn_on()
    asha = sign_in(api, "asha", anonymous)
    for path in ("sessions", "bookmarks"):
        assert len(api.get(f"/api/v1/{path}", headers=asha).json()) == 1
    assert api.get(f"/api/v1/negotiations/{n['id']}", headers=asha).status_code == 200
    ben = sign_in(api, "ben", anonymous)  # already claimed
    assert api.get("/api/v1/sessions", headers=ben).json() == []


def test_one_user_cannot_claim_another(api):
    turn_on()
    asha = sign_in(api, "asha")
    api.post("/api/v1/interviews", json={"topic": "SQL", "difficulty": "Easy"}, headers=asha)
    ben = sign_in(api, "ben", "google:asha")
    assert api.get("/api/v1/sessions", headers=ben).json() == []
    assert len(api.get("/api/v1/sessions", headers=asha).json()) == 1


KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


class Keys:
    def get_signing_key_from_jwt(self, _):
        return type("K", (), {"key": KEY.public_key()})


def google_token(key=KEY, **changes):
    claims = {"iss": "https://accounts.google.com", "aud": "app-id", "sub": "42",
              "exp": int(time.time()) + 300, "email": "a@example.com", "name": "A"}
    claims.update(changes)
    return jwt.encode(claims, key, algorithm="RS256")


def test_google_token_is_checked():
    verifier = GoogleVerifier("app-id", Keys())
    assert verifier.verify(google_token()).id == "google:42"
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    bad = [google_token(aud="another-app"), google_token(iss="https://evil.example"),
           google_token(exp=int(time.time()) - 3600), google_token(key=other), "not-a-token"]
    for credential in bad:
        with pytest.raises(AppError) as e:
            verifier.verify(credential)
        assert e.value.code == "sign_in_failed"


def settings(**values):
    off = {"auth_enabled": False, "postgres_enabled": False, "google_client_id": "",
           "session_secret": "", "database_url": ""}
    return Settings(**{**off, **values})


def test_switches_that_are_off_ignore_their_settings():
    s = settings(google_client_id="app-id", database_url="postgresql://x/y", auth_enabled="")
    assert not s.auth_enabled and s.database == s.database_path


def test_postgres_switch_selects_the_url():
    assert settings(postgres_enabled="true", database_url="postgresql://x/y").database == "postgresql://x/y"


@pytest.mark.parametrize("values", [
    {"auth_enabled": True},
    {"auth_enabled": True, "google_client_id": "app-id", "session_secret": "short"},
    {"postgres_enabled": True},
    {"postgres_enabled": True, "database_url": "mysql://x/y"},
])
def test_switched_on_but_not_set_up_refuses_to_start(values):
    with pytest.raises(ValueError):
        settings(**values)
