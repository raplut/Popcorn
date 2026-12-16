import os

# Point the app at an in-memory database before it's imported, so tests never touch movies.db
os.environ["DATABASE_URL"] = "sqlite://"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

# StaticPool keeps one shared connection, so every session sees the same in-memory database
test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client():
    """A test client with a fresh, empty database for every test."""
    Base.metadata.create_all(bind=test_engine)
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def make_user(client):
    def _make_user(name="Alex"):
        res = client.post("/users", json={"name": name})
        assert res.status_code == 201
        return res.json()["id"]
    return _make_user


@pytest.fixture
def make_movie(client):
    def _make_movie(title, genres, director="Someone", actors=None, release_year=2000):
        res = client.post("/movies", json={
            "title": title,
            "genres": genres,
            "director": director,
            "actors": actors or [],
            "release_year": release_year,
        })
        assert res.status_code == 201, res.text
        return res.json()["id"]
    return _make_movie
