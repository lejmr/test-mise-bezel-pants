# wxmodel

The domain model shared by every Python member: `Station`, `Observation` and `Variable`. Plain frozen dataclasses with
no dependencies, so the libraries and the APIs agree on one shape. Times are timezone-aware UTC.
