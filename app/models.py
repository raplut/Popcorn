from sqlalchemy import Column, Integer, String, ForeignKey, Table, UniqueConstraint
from sqlalchemy.orm import relationship
from .database import Base

# Association tables for the many-to-many relationships.
# A movie can have many genres/actors, and a genre/actor can belong to many movies.
movie_genres = Table(
    "movie_genres",
    Base.metadata,
    Column("movie_id", Integer, ForeignKey("movies.id", ondelete="CASCADE"), primary_key=True),
    Column("genre_id", Integer, ForeignKey("genres.id", ondelete="CASCADE"), primary_key=True),
)

movie_actors = Table(
    "movie_actors",
    Base.metadata,
    Column("movie_id", Integer, ForeignKey("movies.id", ondelete="CASCADE"), primary_key=True),
    Column("actor_id", Integer, ForeignKey("actors.id", ondelete="CASCADE"), primary_key=True),
)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False)

    likes = relationship("Like", back_populates="user", cascade="all, delete-orphan")
    dislikes = relationship("Dislike", back_populates="user", cascade="all, delete-orphan")
    watches = relationship("Watch", back_populates="user", cascade="all, delete-orphan")


class Movie(Base):
    __tablename__ = "movies"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True, nullable=False)
    release_year = Column(Integer)
    director = Column(String, index=True)

    # Sorted alphabetically so API responses are always in the same order
    genres = relationship("Genre", secondary=movie_genres, back_populates="movies", order_by="Genre.name")
    actors = relationship("Actor", secondary=movie_actors, back_populates="movies", order_by="Actor.name")

    likes = relationship("Like", back_populates="movie", cascade="all, delete-orphan")
    dislikes = relationship("Dislike", back_populates="movie", cascade="all, delete-orphan")
    watches = relationship("Watch", back_populates="movie", cascade="all, delete-orphan")


class Genre(Base):
    __tablename__ = "genres"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)

    movies = relationship("Movie", secondary=movie_genres, back_populates="genres")


class Actor(Base):
    __tablename__ = "actors"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)

    movies = relationship("Movie", secondary=movie_actors, back_populates="actors")


# The unique constraints stop a user liking/disliking/watching the same movie twice,
# which would otherwise inflate their recommendation scores.

class Like(Base):
    __tablename__ = "likes"
    __table_args__ = (UniqueConstraint("user_id", "movie_id", name="uq_like_user_movie"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    movie_id = Column(Integer, ForeignKey("movies.id"), nullable=False)

    user = relationship("User", back_populates="likes")
    movie = relationship("Movie", back_populates="likes")


class Dislike(Base):
    __tablename__ = "dislikes"
    __table_args__ = (UniqueConstraint("user_id", "movie_id", name="uq_dislike_user_movie"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    movie_id = Column(Integer, ForeignKey("movies.id"), nullable=False)

    user = relationship("User", back_populates="dislikes")
    movie = relationship("Movie", back_populates="dislikes")


class Watch(Base):
    __tablename__ = "watches"
    __table_args__ = (UniqueConstraint("user_id", "movie_id", name="uq_watch_user_movie"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    movie_id = Column(Integer, ForeignKey("movies.id"), nullable=False)

    movie = relationship("Movie", back_populates="watches")
    user = relationship("User", back_populates="watches")
