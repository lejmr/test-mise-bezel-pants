# simulator

Generates observations of synthetic stations (a daily temperature cycle, humidity that follows it, gusty wind,
showers) and injects the faults quality control has to find: spikes and stuck sensors. Deterministic for a seed.
`python -m simulator --url http://127.0.0.1:8000 --hours 48` registers the stations and sends the batches.
