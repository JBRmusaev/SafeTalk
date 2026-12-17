from database.session import engine
from database.models import Base
import database.models


if __name__ == "__main__":
    Base.metadata.create_all(engine)