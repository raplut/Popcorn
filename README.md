# Popcorn

A movie recommendation REST API built with **FastAPI** and **SQLAlchemy**. Users log the films they've watched, liked and disliked, and Popcorn builds a weighted taste profile from their history to recommend what to watch next.

## Features

- Create users and add movies with genres, director, cast and release year
- Record which movies a user has **watched**, **liked** and **disliked**, and undo any of them
- **Personalised recommendations** scored on genres, directors and actors, with dislikes pushing similar films down
- Normalised relational schema: genres and actors are their own tables, linked to movies through many-to-many association tables
- Data integrity: unique constraints prevent duplicate likes and watches, and duplicate movies are rejected with `409 Conflict`
- Request validation and typed responses with Pydantic
- Filter movies by genre, with pagination
- **25 pytest tests** covering the scoring algorithm and every endpoint
- Seed script with 46 well-known films and a demo user

## Tech Stack

| Layer      | Technology                    |
|------------|-------------------------------|
| Language   | Python                        |
| Framework  | FastAPI, served with Uvicorn  |
| ORM        | SQLAlchemy                    |
| Validation | Pydantic                      |
| Database   | SQLite                        |
| Testing    | pytest, FastAPI TestClient    |

## How Recommendations Work

**1. Build a taste profile** from everything the user has interacted with:

| Interaction | Genres | Director | Actors |
|-------------|--------|----------|--------|
| Like        | +2     | +1       | +1     |
| Watch       | +1     | –        | –      |
| Dislike     | −2     | −1       | −1     |

**2. Score every movie** the user hasn't already liked, disliked or watched:

```
score = Σ genre weights
      + director weight × 2
      + Σ actor weights × 1.5
```

**3. Rank:** movies scoring 0 or less are dropped, and the top results are returned (5 by default, up to 50 with `?limit=`).

Likes count for more than watches because they're a stronger signal of taste. A favourite director or actor appearing again gives a big boost, and a disliked film drags down others like it.

**Example:** the seeded demo user likes *Inception*, *The Dark Knight* and *Blade Runner 2049*. Their top recommendation is *The Prestige*, which shares Christopher Nolan, Christian Bale and Michael Caine with films they liked.

## Getting Started

### Prerequisites

- Python 3.10+

### Installation

```bash
git clone https://github.com/raplut/Popcorn.git
cd Popcorn

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

### Load sample data

```bash
python seed.py
```

This creates `movies.db` with 46 films and a demo user (id `1`). Running it again resets the database.

### Run the server

```bash
python -m uvicorn app.main:app --reload
```

Open **http://127.0.0.1:8000/docs** to explore and test every endpoint in the browser. To see recommendations straight away, try `GET /users/1/recommendations`.

### Run the tests

```bash
python -m pytest
```

Tests run against a fresh in-memory database, so your data in `movies.db` is never touched.

## API Endpoints

| Method   | Endpoint | Description |
|----------|----------|-------------|
| `GET`    | `/` | Health check |
| `POST`   | `/users` | Create a user |
| `GET`    | `/users/{user_id}` | Get a user |
| `POST`   | `/movies` | Add a movie |
| `GET`    | `/movies` | List movies (`?genre=`, `?skip=`, `?limit=`) |
| `GET`    | `/movies/{movie_id}` | Get a movie |
| `GET`    | `/genres` | List all genres |
| `POST` / `DELETE` | `/users/{user_id}/likes/{movie_id}` | Like / unlike a movie |
| `POST` / `DELETE` | `/users/{user_id}/dislikes/{movie_id}` | Dislike / un-dislike a movie |
| `POST` / `DELETE` | `/users/{user_id}/watches/{movie_id}` | Mark / unmark a movie as watched |
| `GET`    | `/users/{user_id}/likes` | Movies a user has liked |
| `GET`    | `/users/{user_id}/dislikes` | Movies a user has disliked |
| `GET`    | `/users/{user_id}/watches` | A user's watch history |
| `GET`    | `/users/{user_id}/recommendations` | Personalised recommendations (`?limit=`) |

Liking a movie removes any existing dislike of it, and vice versa.

## Example Usage

**Add a movie.** Genre names are cleaned up automatically, so `" sci-fi"` and `"Sci-Fi"` become the same genre.

```bash
curl -X POST http://127.0.0.1:8000/movies \
  -H "Content-Type: application/json" \
  -d '{
        "title": "Arrival",
        "genres": ["Sci-Fi", "Drama", "Mystery"],
        "release_year": 2016,
        "director": "Denis Villeneuve",
        "actors": ["Amy Adams", "Jeremy Renner"]
      }'
```

**Like a movie, then get recommendations**

```bash
curl -X POST http://127.0.0.1:8000/users/1/likes/24
curl "http://127.0.0.1:8000/users/1/recommendations?limit=3"
```

```json
[
  {
    "movie": {
      "id": 4,
      "title": "The Prestige",
      "release_year": 2006,
      "director": "Christopher Nolan",
      "genres": ["Drama", "Mystery", "Thriller"],
      "actors": ["Christian Bale", "Hugh Jackman", "Michael Caine", "Scarlett Johansson"]
    },
    "score": 20.0
  }
]
```

## Database Schema

```
users ──< likes >── movies ──< movie_genres >── genres
      ──< dislikes >──     ──< movie_actors >── actors
      ──< watches  >──
```

`likes`, `dislikes` and `watches` each have a unique constraint on `(user_id, movie_id)`.

## Project Structure

```
Popcorn/
├── app/
│   ├── main.py          # FastAPI app and route handlers
│   ├── database.py      # Database engine and session setup
│   ├── models.py        # SQLAlchemy models and association tables
│   ├── schemas.py       # Pydantic request/response schemas
│   └── recommender.py   # Recommendation scoring algorithm
├── tests/
│   ├── conftest.py          # Test client and in-memory database fixtures
│   ├── test_recommender.py  # Unit tests for the scoring algorithm
│   └── test_api.py          # Endpoint tests
├── seed.py              # Loads sample movies and a demo user
└── requirements.txt
```

## Future Improvements

- Import a large real dataset such as MovieLens
- Authentication so users can only change their own history
- Database migrations with Alembic
- Deploy with Docker
