from pydantic import BaseModel, ConfigDict, Field, field_validator

# ---------- Requests ----------

class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class MovieCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    genres: list[str] = Field(min_length=1)
    release_year: int = Field(ge=1880, le=2100)
    director: str = Field(min_length=1)
    actors: list[str] = []

    # Tidy up names so "sci-fi " and "Sci-Fi" don't become two different genres
    @field_validator("genres")
    @classmethod
    def clean_genres(cls, genres):
        return _clean_names(genres, title_case=True)

    @field_validator("actors")
    @classmethod
    def clean_actors(cls, actors):
        return _clean_names(actors, title_case=False)


def _clean_names(names, title_case):
    cleaned = []
    for name in names:
        name = name.strip()
        if title_case:
            name = name.title()
        if name and name not in cleaned:
            cleaned.append(name)
    return cleaned


# ---------- Responses ----------

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class MovieOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    release_year: int | None
    director: str | None
    genres: list[str]
    actors: list[str]

    # The ORM gives Genre/Actor objects, but the API returns just their names
    @field_validator("genres", "actors", mode="before")
    @classmethod
    def names_only(cls, items):
        return [item if isinstance(item, str) else item.name for item in items]


class InteractionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    movie_id: int


class Recommendation(BaseModel):
    movie: MovieOut
    score: float
