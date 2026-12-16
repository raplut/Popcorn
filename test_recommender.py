"""Unit tests for the scoring algorithm, using simple stand-in objects instead of a database."""

from types import SimpleNamespace

import pytest

from app.recommender import (
    ACTOR_MULTIPLIER,
    DIRECTOR_MULTIPLIER,
    build_profile,
    get_recommendations,
    score_movie,
)

_next_id = 0


def movie(title, genres, director="Nobody", actors=()):
    global _next_id
    _next_id += 1
    return SimpleNamespace(
        id=_next_id,
        title=title,
        director=director,
        genres=[SimpleNamespace(name=g) for g in genres],
        actors=[SimpleNamespace(name=a) for a in actors],
    )


def user(likes=(), watches=(), dislikes=()):
    as_interactions = lambda movies: [SimpleNamespace(movie=m, movie_id=m.id) for m in movies]
    return SimpleNamespace(
        likes=as_interactions(likes),
        watches=as_interactions(watches),
        dislikes=as_interactions(dislikes),
    )


# ---------- build_profile ----------

def test_likes_count_double_watches_for_genres():
    liked = movie("A", ["Sci-Fi"])
    watched = movie("B", ["Drama"])

    genres, _, _ = build_profile(user(likes=[liked], watches=[watched]))

    assert genres["Sci-Fi"] == 2
    assert genres["Drama"] == 1


def test_dislikes_lower_genre_director_and_actor_weights():
    liked = movie("A", ["Horror"], director="Peele", actors=["Kaluuya"])
    disliked = movie("B", ["Horror"], director="Peele", actors=["Kaluuya"])

    genres, directors, actors = build_profile(user(likes=[liked], dislikes=[disliked]))

    assert genres["Horror"] == 0
    assert directors["Peele"] == 0
    assert actors["Kaluuya"] == 0


def test_watches_do_not_affect_directors_or_actors():
    watched = movie("A", ["Drama"], director="Nolan", actors=["Bale"])

    _, directors, actors = build_profile(user(watches=[watched]))

    assert directors["Nolan"] == 0
    assert actors["Bale"] == 0


# ---------- score_movie ----------

def test_score_combines_genres_director_and_actors():
    candidate = movie("C", ["Sci-Fi", "Drama"], director="Nolan", actors=["Caine", "Bale"])
    genres = {"Sci-Fi": 2, "Drama": 1}
    directors = {"Nolan": 1}
    actors = {"Caine": 2}

    score = score_movie(candidate, genres, directors, actors)

    assert score == pytest.approx(2 + 1 + 1 * DIRECTOR_MULTIPLIER + 2 * ACTOR_MULTIPLIER)


def test_score_is_zero_with_nothing_in_common():
    candidate = movie("C", ["Western"], director="Leone", actors=["Eastwood"])
    assert score_movie(candidate, {"Sci-Fi": 2}, {"Nolan": 1}, {"Bale": 1}) == 0


# ---------- get_recommendations ----------

def test_already_seen_movies_are_never_recommended():
    liked = movie("Liked", ["Sci-Fi"])
    watched = movie("Watched", ["Sci-Fi"])
    disliked = movie("Disliked", ["Sci-Fi"])
    fresh = movie("Fresh", ["Sci-Fi"])
    u = user(likes=[liked], watches=[watched], dislikes=[disliked])

    titles = [r["movie"].title for r in get_recommendations([liked, watched, disliked, fresh], u)]

    assert titles == ["Fresh"]


def test_movies_scoring_zero_or_less_are_excluded():
    liked = movie("Liked", ["Sci-Fi"])
    disliked = movie("Disliked", ["Romance", "Musical"])
    unrelated = movie("Unrelated", ["Western"])
    unwanted = movie("Unwanted", ["Romance"])
    u = user(likes=[liked], dislikes=[disliked])

    assert get_recommendations([liked, disliked, unrelated, unwanted], u) == []


def test_results_are_sorted_by_score_and_limited():
    liked = movie("Liked", ["Sci-Fi", "Action"], director="Nolan")
    weak = movie("Weak", ["Action"])
    strong = movie("Strong", ["Sci-Fi", "Action"], director="Nolan")
    medium = movie("Medium", ["Sci-Fi", "Action"])
    u = user(likes=[liked])

    results = get_recommendations([liked, weak, strong, medium], u, limit=2)

    assert [r["movie"].title for r in results] == ["Strong", "Medium"]
    assert results[0]["score"] > results[1]["score"]


def test_user_with_no_history_gets_no_recommendations():
    assert get_recommendations([movie("A", ["Drama"])], user()) == []
