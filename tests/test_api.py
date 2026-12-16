"""Endpoint tests using FastAPI's TestClient against a fresh in-memory database."""


# ---------- Users and movies ----------

def test_home(client):
    assert client.get("/").json() == {"message": "API is running"}


def test_create_and_get_user(client, make_user):
    user_id = make_user("Alex")
    assert client.get(f"/users/{user_id}").json() == {"id": user_id, "name": "Alex"}


def test_missing_user_returns_404(client):
    assert client.get("/users/999").status_code == 404


def test_create_movie_cleans_genre_and_actor_names(client):
    res = client.post("/movies", json={
        "title": "Inception",
        "genres": [" sci-fi", "Action", "SCI-FI"],
        "director": "Christopher Nolan",
        "actors": ["Leonardo DiCaprio ", "Elliot Page"],
        "release_year": 2010,
    })

    assert res.status_code == 201
    body = res.json()
    assert body["genres"] == ["Action", "Sci-Fi"]
    assert body["actors"] == ["Elliot Page", "Leonardo DiCaprio"]


def test_genres_and_actors_are_shared_between_movies(client, make_movie):
    make_movie("Inception", ["Sci-Fi"], actors=["Tom Hardy"])
    make_movie("Mad Max: Fury Road", ["Sci-Fi"], actors=["Tom Hardy"])

    assert client.get("/genres").json() == ["Sci-Fi"]


def test_duplicate_movie_returns_409(client, make_movie):
    make_movie("Inception", ["Sci-Fi"], release_year=2010)
    res = client.post("/movies", json={
        "title": "Inception", "genres": ["Sci-Fi"], "director": "Nolan", "release_year": 2010,
    })
    assert res.status_code == 409


def test_movie_without_genres_is_rejected(client):
    res = client.post("/movies", json={
        "title": "Nothing", "genres": [], "director": "Nobody", "release_year": 2000,
    })
    assert res.status_code == 422


def test_filter_movies_by_genre(client, make_movie):
    make_movie("Get Out", ["Horror", "Thriller"])
    make_movie("Up", ["Animation"])

    titles = [m["title"] for m in client.get("/movies", params={"genre": "horror"}).json()]

    assert titles == ["Get Out"]


# ---------- Likes, dislikes and watches ----------

def test_like_unknown_user_or_movie_returns_404(client, make_user, make_movie):
    user_id = make_user()
    movie_id = make_movie("Up", ["Animation"])

    assert client.post(f"/users/999/likes/{movie_id}").status_code == 404
    assert client.post(f"/users/{user_id}/likes/999").status_code == 404


def test_liking_twice_returns_409(client, make_user, make_movie):
    user_id = make_user()
    movie_id = make_movie("Up", ["Animation"])

    assert client.post(f"/users/{user_id}/likes/{movie_id}").status_code == 201
    assert client.post(f"/users/{user_id}/likes/{movie_id}").status_code == 409
    assert len(client.get(f"/users/{user_id}/likes").json()) == 1


def test_liking_removes_an_existing_dislike(client, make_user, make_movie):
    user_id = make_user()
    movie_id = make_movie("Up", ["Animation"])

    client.post(f"/users/{user_id}/dislikes/{movie_id}")
    client.post(f"/users/{user_id}/likes/{movie_id}")

    assert client.get(f"/users/{user_id}/dislikes").json() == []
    assert [m["title"] for m in client.get(f"/users/{user_id}/likes").json()] == ["Up"]


def test_unlike(client, make_user, make_movie):
    user_id = make_user()
    movie_id = make_movie("Up", ["Animation"])
    client.post(f"/users/{user_id}/likes/{movie_id}")

    assert client.delete(f"/users/{user_id}/likes/{movie_id}").status_code == 204
    assert client.get(f"/users/{user_id}/likes").json() == []
    assert client.delete(f"/users/{user_id}/likes/{movie_id}").status_code == 404


def test_watch_history(client, make_user, make_movie):
    user_id = make_user()
    movie_id = make_movie("Up", ["Animation"])

    assert client.post(f"/users/{user_id}/watches/{movie_id}").status_code == 201
    assert [m["title"] for m in client.get(f"/users/{user_id}/watches").json()] == ["Up"]


# ---------- Recommendations ----------

def test_recommendations_end_to_end(client, make_user, make_movie):
    user_id = make_user()
    inception = make_movie("Inception", ["Sci-Fi", "Action"], director="Christopher Nolan", actors=["Tom Hardy"])
    superbad = make_movie("Superbad", ["Comedy"], director="Greg Mottola", actors=["Jonah Hill"])
    make_movie("Interstellar", ["Sci-Fi", "Drama"], director="Christopher Nolan")
    make_movie("Mad Max: Fury Road", ["Action", "Sci-Fi"], director="George Miller", actors=["Tom Hardy"])
    make_movie("The Matrix", ["Action", "Sci-Fi"], director="The Wachowskis")
    make_movie("21 Jump Street", ["Comedy", "Action"], director="Phil Lord", actors=["Jonah Hill"])
    make_movie("Up", ["Animation"], director="Pete Docter")

    client.post(f"/users/{user_id}/likes/{inception}")
    client.post(f"/users/{user_id}/dislikes/{superbad}")

    res = client.get(f"/users/{user_id}/recommendations")
    assert res.status_code == 200
    results = res.json()
    titles = [r["movie"]["title"] for r in results]

    # Same genres + Tom Hardy beats same genres alone, and liked/disliked films never appear
    assert titles[0] == "Mad Max: Fury Road"
    assert "Inception" not in titles and "Superbad" not in titles
    # Unrelated films, and films dragged down by the dislike, are left out
    assert "Up" not in titles and "21 Jump Street" not in titles
    assert [r["score"] for r in results] == sorted([r["score"] for r in results], reverse=True)


def test_recommendation_limit(client, make_user, make_movie):
    user_id = make_user()
    liked = make_movie("Liked", ["Drama"])
    for i in range(8):
        make_movie(f"Drama {i}", ["Drama"])
    client.post(f"/users/{user_id}/likes/{liked}")

    assert len(client.get(f"/users/{user_id}/recommendations").json()) == 5
    assert len(client.get(f"/users/{user_id}/recommendations", params={"limit": 3}).json()) == 3


def test_recommendations_for_missing_user_return_404(client):
    assert client.get("/users/999/recommendations").status_code == 404
