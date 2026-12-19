from fastapi import Request
from app.database.session import transaction


def get_db(request: Request):
    with transaction(request.app.state.engine) as session:
        yield session
