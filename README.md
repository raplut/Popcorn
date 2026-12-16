# Popcorn

A movie recommendation REST API built with **FastAPI** and **SQLAlchemy**. Users log the films they've watched and liked, and Popcorn builds a taste profile from their history to recommend what to watch next.

## Features

- Create users and add movies with genres, director, cast and release year
- Record which movies a user has **watched** and **liked**
- Get **personalised top-5 recommendations** scored on genres, directors and actors
- Interactive API documentation generated automatically by FastAPI (Swagger UI)
- SQLite database included, with sample data to try straight away

## Tech Stack

| Layer      | Technology                  |
|------------|-----------------------------|
| Language   | Python                      |
| Framework  | FastAPI, served with Uvicorn |
| ORM        | SQLAlchemy                  |
| Validation | Pydantic                    |
| Database   | SQLite                      |

## How Recommendations Work

Popcorn builds a weighted taste profile from each user's history, then scores every movie they haven't already seen or liked.

**1. Build the profile**

| Signal | Weight |
|--------|--------|
| Genre of a **liked** movie | +2 per genre |
| Genre of a **watched** movie | +1 per genre |
| Director of a liked movie | +1 per liked film |
| Actor in a liked movie | +1 per liked film |

**2. Score each candidate movie**

```
score = Σ genre weights
      + (director weight × 2)
      + Σ (actor weight × 1.5)
```

**3. Rank:** movies the user has already watched or liked, or that score 0, are filtered out. The five highest-scoring movies are returned.

Likes count for more than watches because they're a stronger signal of taste. A favourite director or actor appearing again also gives a movie a significant boost.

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

### Run the server

```bash
python -m uvicorn app.main:app --reload
```

The API runs at `http://127.0.0.1:8000`. Open **`http://127.0.0.1:8000/docs`** to explore and test every endpoint in the browser.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/` | Health check |
| `POST` | `/users` | Create a user |
| `POST` | `/movies` | Add a movie |
| `GET`  | `/movies` | List all movies |
| `POST` | `/users/{user_id}/likes/{movie_id}` | Like a movie |
| `POST` | `/users/{user_id}/watches/{movie_id}` | Mark a movie as watched |
| `GET`  | `/users/{user_id}/likes` | Get a user's likes |
| `GET`  | `/users/{user_id}/watches` | Get a user's watch history |
| `GET`  | `/users/{user_id}/recommendations` | Get top-5 recommendations |

## Example Usage

**Create a user**

```bash
curl -X POST http://127.0.0.1:8000/users \
  -H "Content-Type: application/json" \
  -d '{"name": "Alex"}'
```

**Add a movie.** Genres and actors are comma-separated strings.

```bash
curl -X POST http://127.0.0.1:8000/movies \
  -H "Content-Type: application/json" \
  -d '{
        "title": "Inception",
        "genres": "Sci-Fi, Action, Thriller",
        "release_year": 2010,
        "director": "Christopher Nolan",
        "actors": "Leonardo DiCaprio, Joseph Gordon-Levitt, Elliot Page"
      }'
```

**Like a movie, then get recommendations**

```bash
curl -X POST http://127.0.0.1:8000/users/1/likes/1
curl http://127.0.0.1:8000/users/1/recommendations
```

Recommendations come back as a list of movies, each paired with its score:

```json
[
  {
    "movie": { "id": 4, "title": "...", "genres": "...", "director": "...", "...": "..." },
    "score": 9.5
  }
]
```

## Project Structure

```
Popcorn/
├── app/
│   ├── main.py          # FastAPI app and route handlers
│   ├── database.py      # Database engine and session setup
│   ├── models.py        # SQLAlchemy models: User, Movie, Like, Watch
│   ├── schemas.py       # Pydantic request schemas
│   └── recommender.py   # Recommendation scoring algorithm
├── movies.db            # SQLite database with sample data
└── requirements.txt
```

## Future Improvements

- Dislikes that lower the scores of similar movies
- Normalised genre and actor tables instead of comma-separated strings
- Prevent duplicate likes and watches
- Unit tests with pytest
- Authentication for user endpoints
