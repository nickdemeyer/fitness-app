#online begint database leeg, dit script maakt de tabellen eenmalig aan
from database import engine
from models import Base

Base.metadata.create_all(engine)
print("Tables created")