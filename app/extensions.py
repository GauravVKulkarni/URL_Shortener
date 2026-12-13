from flasgger import Swagger
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """SQLAlchemy 2.0 declarative base class for all ORM models."""
    pass


# Instantiate extensions without binding them to a specific Flask `app` object yet.
# They will be bound later inside `create_app()` via `.init_app(app)`.
db = SQLAlchemy(model_class=Base)
swagger = Swagger()
