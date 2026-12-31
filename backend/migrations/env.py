import os

from alembic import context
from backend.database import postgres_engine
from backend.models import Base


def migrate(conn):
    context.configure(connection=conn, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


connection = context.config.attributes.get("connection")
if connection is None:
    engine = postgres_engine(os.environ["DATABASE_URL"])
    with engine.connect() as connection:
        migrate(connection)
else:
    migrate(connection)
