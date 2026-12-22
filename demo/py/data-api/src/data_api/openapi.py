import json

from data_api.app import app

print(json.dumps(app.openapi(), indent=2, sort_keys=True))
