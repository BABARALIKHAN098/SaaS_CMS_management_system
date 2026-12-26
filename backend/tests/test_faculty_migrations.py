import os
from uuid import uuid4

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from test_faculty import test_constraints as check_constraints


def test_faculty_migrations():
    url = os.getenv("FACULTY_TEST_DATABASE", "sqlite://")
    args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    engine = create_engine(url, connect_args=args)
    config = Config("alembic.ini")
    with engine.connect() as connection:
        if engine.dialect.name == "postgresql":
            schema = "faculty_test_" + uuid4().hex
            connection.exec_driver_sql(f"CREATE SCHEMA {schema}")
            connection.exec_driver_sql(f"SET LOCAL search_path TO {schema}")
        else:
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
        command.downgrade(config, "base")
        command.upgrade(config, "head")
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            check_constraints(session)
        connection.rollback()
    engine.dispose()
