"""Reset the database and fill it with sample movies and a demo user.

Run with: python seed.py
"""

from app.database import Base, SessionLocal, engine
from app import models, schemas
from app.main import get_or_create

# (title, year, director, genres, actors)
MOVIES = [
    ("The Dark Knight", 2008, "Christopher Nolan", ["Action", "Crime", "Drama"], ["Christian Bale", "Heath Ledger", "Aaron Eckhart", "Michael Caine"]),
    ("Inception", 2010, "Christopher Nolan", ["Action", "Sci-Fi", "Thriller"], ["Leonardo DiCaprio", "Joseph Gordon-Levitt", "Elliot Page", "Tom Hardy"]),
    ("Interstellar", 2014, "Christopher Nolan", ["Sci-Fi", "Drama", "Adventure"], ["Matthew McConaughey", "Anne Hathaway", "Jessica Chastain", "Michael Caine"]),
    ("The Prestige", 2006, "Christopher Nolan", ["Drama", "Mystery", "Thriller"], ["Christian Bale", "Hugh Jackman", "Scarlett Johansson", "Michael Caine"]),
    ("Oppenheimer", 2023, "Christopher Nolan", ["Drama", "History"], ["Cillian Murphy", "Emily Blunt", "Robert Downey Jr.", "Matt Damon"]),
    ("Dunkirk", 2017, "Christopher Nolan", ["War", "Drama", "History"], ["Fionn Whitehead", "Tom Hardy", "Kenneth Branagh", "Cillian Murphy"]),
    ("The Departed", 2006, "Martin Scorsese", ["Crime", "Drama", "Thriller"], ["Leonardo DiCaprio", "Matt Damon", "Jack Nicholson", "Mark Wahlberg"]),
    ("Shutter Island", 2010, "Martin Scorsese", ["Mystery", "Thriller"], ["Leonardo DiCaprio", "Mark Ruffalo", "Ben Kingsley"]),
    ("The Wolf of Wall Street", 2013, "Martin Scorsese", ["Comedy", "Crime", "Drama"], ["Leonardo DiCaprio", "Jonah Hill", "Margot Robbie"]),
    ("Goodfellas", 1990, "Martin Scorsese", ["Crime", "Drama"], ["Robert De Niro", "Ray Liotta", "Joe Pesci"]),
    ("Pulp Fiction", 1994, "Quentin Tarantino", ["Crime", "Drama"], ["John Travolta", "Samuel L. Jackson", "Uma Thurman", "Bruce Willis"]),
    ("Django Unchained", 2012, "Quentin Tarantino", ["Western", "Drama"], ["Jamie Foxx", "Christoph Waltz", "Leonardo DiCaprio", "Samuel L. Jackson"]),
    ("Once Upon a Time in Hollywood", 2019, "Quentin Tarantino", ["Comedy", "Drama"], ["Leonardo DiCaprio", "Brad Pitt", "Margot Robbie"]),
    ("Inglourious Basterds", 2009, "Quentin Tarantino", ["War", "Drama", "Adventure"], ["Brad Pitt", "Christoph Waltz", "Mélanie Laurent"]),
    ("Fight Club", 1999, "David Fincher", ["Drama", "Thriller"], ["Brad Pitt", "Edward Norton", "Helena Bonham Carter"]),
    ("Se7en", 1995, "David Fincher", ["Crime", "Mystery", "Thriller"], ["Brad Pitt", "Morgan Freeman", "Gwyneth Paltrow"]),
    ("The Social Network", 2010, "David Fincher", ["Drama", "Biography"], ["Jesse Eisenberg", "Andrew Garfield", "Justin Timberlake"]),
    ("Gone Girl", 2014, "David Fincher", ["Mystery", "Thriller", "Drama"], ["Ben Affleck", "Rosamund Pike"]),
    ("The Shawshank Redemption", 1994, "Frank Darabont", ["Drama"], ["Tim Robbins", "Morgan Freeman"]),
    ("The Matrix", 1999, "The Wachowskis", ["Action", "Sci-Fi"], ["Keanu Reeves", "Laurence Fishburne", "Carrie-Anne Moss"]),
    ("John Wick", 2014, "Chad Stahelski", ["Action", "Thriller"], ["Keanu Reeves", "Willem Dafoe"]),
    ("Blade Runner 2049", 2017, "Denis Villeneuve", ["Sci-Fi", "Drama", "Mystery"], ["Ryan Gosling", "Harrison Ford", "Ana de Armas"]),
    ("Dune", 2021, "Denis Villeneuve", ["Sci-Fi", "Adventure", "Drama"], ["Timothée Chalamet", "Rebecca Ferguson", "Zendaya", "Oscar Isaac"]),
    ("Arrival", 2016, "Denis Villeneuve", ["Sci-Fi", "Drama", "Mystery"], ["Amy Adams", "Jeremy Renner"]),
    ("Prisoners", 2013, "Denis Villeneuve", ["Crime", "Drama", "Thriller"], ["Hugh Jackman", "Jake Gyllenhaal"]),
    ("La La Land", 2016, "Damien Chazelle", ["Musical", "Romance", "Drama"], ["Ryan Gosling", "Emma Stone"]),
    ("Whiplash", 2014, "Damien Chazelle", ["Drama", "Music"], ["Miles Teller", "J.K. Simmons"]),
    ("Drive", 2011, "Nicolas Winding Refn", ["Crime", "Drama", "Thriller"], ["Ryan Gosling", "Carey Mulligan"]),
    ("Barbie", 2023, "Greta Gerwig", ["Comedy", "Fantasy"], ["Margot Robbie", "Ryan Gosling"]),
    ("Little Women", 2019, "Greta Gerwig", ["Drama", "Romance"], ["Saoirse Ronan", "Florence Pugh", "Emma Watson", "Timothée Chalamet"]),
    ("Lady Bird", 2017, "Greta Gerwig", ["Comedy", "Drama"], ["Saoirse Ronan", "Laurie Metcalf", "Timothée Chalamet"]),
    ("Toy Story", 1995, "John Lasseter", ["Animation", "Comedy", "Family"], ["Tom Hanks", "Tim Allen"]),
    ("Up", 2009, "Pete Docter", ["Animation", "Adventure", "Family"], ["Ed Asner"]),
    ("Inside Out", 2015, "Pete Docter", ["Animation", "Comedy", "Family"], ["Amy Poehler", "Phyllis Smith"]),
    ("Spirited Away", 2001, "Hayao Miyazaki", ["Animation", "Fantasy", "Family"], ["Rumi Hiiragi", "Miyu Irino"]),
    ("Get Out", 2017, "Jordan Peele", ["Horror", "Mystery", "Thriller"], ["Daniel Kaluuya", "Allison Williams"]),
    ("Nope", 2022, "Jordan Peele", ["Horror", "Sci-Fi"], ["Daniel Kaluuya", "Keke Palmer"]),
    ("Hereditary", 2018, "Ari Aster", ["Horror", "Drama"], ["Toni Collette", "Alex Wolff"]),
    ("Parasite", 2019, "Bong Joon Ho", ["Thriller", "Drama", "Comedy"], ["Song Kang-ho", "Choi Woo-shik", "Park So-dam"]),
    ("Mad Max: Fury Road", 2015, "George Miller", ["Action", "Adventure", "Sci-Fi"], ["Tom Hardy", "Charlize Theron"]),
    ("Superbad", 2007, "Greg Mottola", ["Comedy"], ["Jonah Hill", "Michael Cera"]),
    ("The Grand Budapest Hotel", 2014, "Wes Anderson", ["Comedy", "Adventure"], ["Ralph Fiennes", "Tony Revolori", "Saoirse Ronan"]),
    ("Forrest Gump", 1994, "Robert Zemeckis", ["Drama", "Romance"], ["Tom Hanks", "Robin Wright"]),
    ("Saving Private Ryan", 1998, "Steven Spielberg", ["War", "Drama"], ["Tom Hanks", "Matt Damon"]),
    ("Jurassic Park", 1993, "Steven Spielberg", ["Adventure", "Sci-Fi"], ["Sam Neill", "Laura Dern", "Jeff Goldblum"]),
    ("Top Gun: Maverick", 2022, "Joseph Kosinski", ["Action", "Drama"], ["Tom Cruise", "Miles Teller"]),
]

# A demo user so recommendations work straight away
DEMO_LIKES = ["Inception", "The Dark Knight", "Blade Runner 2049"]
DEMO_WATCHES = ["Interstellar"]
DEMO_DISLIKES = ["Superbad"]


def seed():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        movies = {}
        for title, year, director, genres, actors in MOVIES:
            # Validate through the same schema the API uses, so names are cleaned the same way
            data = schemas.MovieCreate(title=title, release_year=year, director=director, genres=genres, actors=actors)
            movie = models.Movie(
                title=data.title,
                release_year=data.release_year,
                director=data.director,
                genres=[get_or_create(db, models.Genre, g) for g in data.genres],
                actors=[get_or_create(db, models.Actor, a) for a in data.actors],
            )
            db.add(movie)
            db.flush()  # Writes pending genres/actors so get_or_create finds them next time
            movies[title] = movie

        demo = models.User(name="Demo User")
        db.add(demo)
        db.flush()

        for title in DEMO_LIKES:
            db.add(models.Like(user_id=demo.id, movie_id=movies[title].id))
        for title in DEMO_WATCHES:
            db.add(models.Watch(user_id=demo.id, movie_id=movies[title].id))
        for title in DEMO_DISLIKES:
            db.add(models.Dislike(user_id=demo.id, movie_id=movies[title].id))

        db.commit()
        print(f"Seeded {len(MOVIES)} movies and demo user (id {demo.id})")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
