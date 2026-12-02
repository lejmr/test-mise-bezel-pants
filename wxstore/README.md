# wxstore

Stations and observations in SQLite (the standard library's `sqlite3`). `Store.open(settings.database)` takes the
`database` section of wxconfig. One row per station, time and variable, so a station that reports a subset of the
variables stores no empty columns.
