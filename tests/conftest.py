import os


# app.db validates its connection settings when imported. Tests replace the
# session factory with an in-memory fake, so these values are never connected.
os.environ["DB_HOST"] = "127.0.0.1"
os.environ["DB_PORT"] = "5432"
os.environ["DB_NAME"] = "test_db"
os.environ["DB_USER"] = "test_user"
os.environ["DB_PASSWORD"] = "test_password"
