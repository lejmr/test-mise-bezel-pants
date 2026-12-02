# cli

`wx`, the command line of the operators, over the database wxconfig names (`WX_DB_PATH`, `WX_PROFILE`).

```sh
wx stations                 # every station with its newest observation
wx summary praha --days 7   # min, max and mean per day and variable
wx prune                    # delete observations older than database.retention
wx qc praha                 # what quality control flags, without the admin API
```
