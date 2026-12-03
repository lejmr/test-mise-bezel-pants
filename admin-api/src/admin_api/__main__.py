import uvicorn

from wxconfig import load

from .app import create_app

settings = load()
uvicorn.run(create_app(settings=settings), host=settings.http.host, port=settings.http.port)
