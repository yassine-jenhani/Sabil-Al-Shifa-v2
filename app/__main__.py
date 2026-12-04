"""python -m app : lance le serveur (http://localhost:8000)."""
import uvicorn

uvicorn.run("app.main:app", host="127.0.0.1", port=8000)
