# wxconfig

The configuration of every wx service as typed settings. The packaged `defaults.conf` is the first layer; a service
reads it through `wxconfig.load()`. Values come from HOCON, so a layer can refer to environment variables
(`${?WX_DB_PATH}`) and write durations as `5s`.
