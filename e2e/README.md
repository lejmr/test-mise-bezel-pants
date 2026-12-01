# e2e

Tests only: the three APIs in one process over one database, fed by the simulator. A station sends observations with
injected faults, quality control flags them, an operator approves the proposed corrections and the data API serves the
corrected series.
