import uvicorn

from wxconfig import configure_logging, load

from .app import create_app

settings = load()
configure_logging(settings, "ingest-api")
uvicorn.run(create_app(settings=settings), host=settings.http.host, port=settings.http.port)
