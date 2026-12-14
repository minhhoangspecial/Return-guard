"""ReturnGuard ASGI entrypoint for Uvicorn (e.g. `uvicorn main:app`)."""
from app.factory import create_app

app = create_app()
