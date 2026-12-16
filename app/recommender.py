from collections import Counter

# ---------- Scoring weights ----------
# How much each interaction adds to (or takes from) the user's taste profile
LIKE_WEIGHT = 2
WATCH_WEIGHT = 1
DISLIKE_WEIGHT = -2

# How much a matching director/actor counts compared with a matching genre
DIRECTOR_MULTIPLIER = 2
ACTOR_MULTIPLIER = 1.5


def build_profile(user):
    """Build a user's taste profile from their likes, watches and dislikes.

    Returns three Counters (genre, director, actor -> weight). Watches only
    affect genres, because watching a film says less about taste than liking it.
    """
    genre_counts = Counter()
    director_counts = Counter()
    actor_counts = Counter()

    for like in user.likes:
        _add_movie(like.movie, LIKE_WEIGHT, genre_counts, director_counts, actor_counts, people_weight=1)

    for dislike in user.dislikes:
        _add_movie(dislike.movie, DISLIKE_WEIGHT, genre_counts, director_counts, actor_counts, people_weight=-1)

    for watch in user.watches:
        for genre in watch.movie.genres:
            genre_counts[genre.name] += WATCH_WEIGHT

    return genre_counts, director_counts, actor_counts


def _add_movie(movie, genre_weight, genre_counts, director_counts, actor_counts, people_weight):
    for genre in movie.genres:
        genre_counts[genre.name] += genre_weight

    if movie.director:
        director_counts[movie.director] += people_weight

    for actor in movie.actors:
        actor_counts[actor.name] += people_weight


def score_movie(movie, genre_counts, director_counts, actor_counts):
    """Score a movie against a taste profile. Higher means a better match."""
    score = 0

    for genre in movie.genres:
        score += genre_counts.get(genre.name, 0)

    score += director_counts.get(movie.director, 0) * DIRECTOR_MULTIPLIER

    for actor in movie.actors:
        score += actor_counts.get(actor.name, 0) * ACTOR_MULTIPLIER

    return score


def get_recommendations(movies, user, limit=5):
    """Return the user's top `limit` movies as [{"movie": Movie, "score": float}].

    Movies the user has already liked, disliked or watched are skipped, as are
    movies that don't score above zero (nothing in common with the user's taste).
    """
    genre_counts, director_counts, actor_counts = build_profile(user)

    seen = {i.movie_id for i in user.likes}
    seen |= {i.movie_id for i in user.dislikes}
    seen |= {i.movie_id for i in user.watches}

    recommendations = []

    for movie in movies:
        if movie.id in seen:
            continue

        score = score_movie(movie, genre_counts, director_counts, actor_counts)

        if score <= 0:
            continue

        recommendations.append({"movie": movie, "score": score})

    # Highest score first; ties broken by title so results are predictable
    recommendations.sort(key=lambda r: (-r["score"], r["movie"].title))

    return recommendations[:limit]
