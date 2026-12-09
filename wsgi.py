from app import app, init_db

init_db()

application = app

__all__ = ["application"]
