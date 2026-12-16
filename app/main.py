# Run with: python -m uvicorn app.main:app --reload

from fastapi import FastAPI, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, selectinload
from .database import Base, engine, get_db
from . import models, schemas
from .recommender import get_recommendations

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Popcorn - Movie Recommendation API",
    description="An API that recommends movies based on your watch history, likes and dislikes",
    version="2.0.0"
)

# Load genres and actors with movies in one go, instead of one query per movie
MOVIE_LOAD_OPTIONS = (selectinload(models.Movie.genres), selectinload(models.Movie.actors))


# ---------- Helpers ----------

def get_user_or_404(db: Session, user_id: int) -> models.User:
    user = db.get(models.User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


def get_movie_or_404(db: Session, movie_id: int) -> models.Movie:
    movie = db.get(models.Movie, movie_id)
    if movie is None:
        raise HTTPException(status_code=404, detail="Movie not found")
    return movie


def get_or_create(db: Session, model, name: str):
    """Return the Genre/Actor with this name, creating it if it doesn't exist yet."""
    instance = db.query(model).filter(model.name == name).first()
    if instance is None:
        instance = model(name=name)
        db.add(instance)
    return instance


def find_interaction(db: Session, model, user_id: int, movie_id: int):
    return db.query(model).filter(model.user_id == user_id, model.movie_id == movie_id).first()


def add_interaction(db: Session, model, user_id: int, movie_id: int, opposite=None):
    """Record a like/dislike/watch. Rejects duplicates with 409 Conflict.

    If `opposite` is given (Dislike for a Like, and vice versa), any existing
    opposite interaction is removed, since you can't like and dislike a film.
    """
    get_user_or_404(db, user_id)
    get_movie_or_404(db, movie_id)

    if find_interaction(db, model, user_id, movie_id):
        raise HTTPException(status_code=409, detail=f"Movie already in user's {model.__tablename__}")

    if opposite is not None:
        existing_opposite = find_interaction(db, opposite, user_id, movie_id)
        if existing_opposite:
            db.delete(existing_opposite)

    interaction = model(user_id=user_id, movie_id=movie_id)
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


def remove_interaction(db: Session, model, user_id: int, movie_id: int):
    interaction = find_interaction(db, model, user_id, movie_id)
    if interaction is None:
        raise HTTPException(status_code=404, detail=f"Movie not in user's {model.__tablename__}")
    db.delete(interaction)
    db.commit()


def movies_for(db: Session, model, user_id: int):
    """All movies a user has liked/disliked/watched."""
    get_user_or_404(db, user_id)
    return (
        db.query(models.Movie)
        .join(model, model.movie_id == models.Movie.id)
        .filter(model.user_id == user_id)
        .options(*MOVIE_LOAD_OPTIONS)
        .order_by(models.Movie.title)
        .all()
    )


# ---------- Routes ----------

@app.get("/")
def home():
    return {"message": "API is running"}


# Users

@app.post("/users", response_model=schemas.UserOut, status_code=status.HTTP_201_CREATED)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    new_user = models.User(name=user.name)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)  # Refresh to get the new user's id
    return new_user


@app.get("/users/{user_id}", response_model=schemas.UserOut)
def get_user(user_id: int, db: Session = Depends(get_db)):
    return get_user_or_404(db, user_id)


# Movies

@app.post("/movies", response_model=schemas.MovieOut, status_code=status.HTTP_201_CREATED)
def create_movie(movie: schemas.MovieCreate, db: Session = Depends(get_db)):
    duplicate = db.query(models.Movie).filter(
        models.Movie.title == movie.title,
        models.Movie.release_year == movie.release_year,
    ).first()
    if duplicate:
        raise HTTPException(status_code=409, detail="Movie already exists")

    new_movie = models.Movie(
        title=movie.title,
        release_year=movie.release_year,
        director=movie.director,
        genres=[get_or_create(db, models.Genre, g) for g in movie.genres],
        actors=[get_or_create(db, models.Actor, a) for a in movie.actors],
    )

    db.add(new_movie)
    db.commit()
    db.refresh(new_movie)
    return new_movie


@app.get("/movies", response_model=list[schemas.MovieOut])
def get_movies(
    genre: str | None = Query(None, description="Only return movies in this genre"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    query = db.query(models.Movie).options(*MOVIE_LOAD_OPTIONS)

    if genre:
        query = query.filter(models.Movie.genres.any(models.Genre.name == genre.strip().title()))

    return query.order_by(models.Movie.id).offset(skip).limit(limit).all()


@app.get("/movies/{movie_id}", response_model=schemas.MovieOut)
def get_movie(movie_id: int, db: Session = Depends(get_db)):
    return get_movie_or_404(db, movie_id)


@app.get("/genres", response_model=list[str])
def get_genres(db: Session = Depends(get_db)):
    return [g.name for g in db.query(models.Genre).order_by(models.Genre.name).all()]


# Likes

@app.post("/users/{user_id}/likes/{movie_id}", response_model=schemas.InteractionOut, status_code=status.HTTP_201_CREATED)
def like_movie(user_id: int, movie_id: int, db: Session = Depends(get_db)):
    return add_interaction(db, models.Like, user_id, movie_id, opposite=models.Dislike)


@app.delete("/users/{user_id}/likes/{movie_id}", status_code=status.HTTP_204_NO_CONTENT)
def unlike_movie(user_id: int, movie_id: int, db: Session = Depends(get_db)):
    remove_interaction(db, models.Like, user_id, movie_id)


@app.get("/users/{user_id}/likes", response_model=list[schemas.MovieOut])
def get_likes(user_id: int, db: Session = Depends(get_db)):
    return movies_for(db, models.Like, user_id)


# Dislikes

@app.post("/users/{user_id}/dislikes/{movie_id}", response_model=schemas.InteractionOut, status_code=status.HTTP_201_CREATED)
def dislike_movie(user_id: int, movie_id: int, db: Session = Depends(get_db)):
    return add_interaction(db, models.Dislike, user_id, movie_id, opposite=models.Like)


@app.delete("/users/{user_id}/dislikes/{movie_id}", status_code=status.HTTP_204_NO_CONTENT)
def undislike_movie(user_id: int, movie_id: int, db: Session = Depends(get_db)):
    remove_interaction(db, models.Dislike, user_id, movie_id)


@app.get("/users/{user_id}/dislikes", response_model=list[schemas.MovieOut])
def get_dislikes(user_id: int, db: Session = Depends(get_db)):
    return movies_for(db, models.Dislike, user_id)


# Watches

@app.post("/users/{user_id}/watches/{movie_id}", response_model=schemas.InteractionOut, status_code=status.HTTP_201_CREATED)
def watch_movie(user_id: int, movie_id: int, db: Session = Depends(get_db)):
    return add_interaction(db, models.Watch, user_id, movie_id)


@app.delete("/users/{user_id}/watches/{movie_id}", status_code=status.HTTP_204_NO_CONTENT)
def unwatch_movie(user_id: int, movie_id: int, db: Session = Depends(get_db)):
    remove_interaction(db, models.Watch, user_id, movie_id)


@app.get("/users/{user_id}/watches", response_model=list[schemas.MovieOut])
def get_watches(user_id: int, db: Session = Depends(get_db)):
    return movies_for(db, models.Watch, user_id)


# Recommendations

@app.get("/users/{user_id}/recommendations", response_model=list[schemas.Recommendation])
def get_user_recommendations(
    user_id: int,
    limit: int = Query(5, ge=1, le=50),
    db: Session = Depends(get_db),
):
    user = get_user_or_404(db, user_id)
    movies = db.query(models.Movie).options(*MOVIE_LOAD_OPTIONS).all()
    return get_recommendations(movies, user, limit=limit)
