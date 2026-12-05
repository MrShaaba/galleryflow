# GalleryFlow

GalleryFlow is a visitor-level discrete-event model for multi-room exhibitions. It turns timed arrival batches and room itineraries into occupancy, queue and waiting-time traces. The browser provides an event-time scrubber, occupancy dots, room utilization and per-visitor visit records.

## Input model

- `horizon_minutes`: integer 1–10,000, default 120. This is the observation endpoint, not a forced evacuation.
- `rooms`: 1–12 rooms, each with unique `id`, integer `capacity` 1–2,000 and integer `dwell_minutes` 1–1,000.
- `arrivals`: 1–100 batches, each with unique `id`, integer `minute` 0–10,000, integer `count` 1–2,000 and `route` of 1–12 known room ids. A room can be revisited.
- Total visitor count across batches cannot exceed 2,000.

Every batch expands to named synthetic visitors. A route is fixed, with no choice or shortest-path inference. All visitors in a room share that room's dwell time. Arrival batch order is the tie breaker between simultaneous external arrivals. Reordering equally timed batches can change who waits first.

## Event ordering and accounting

At a timestamp, all departures occur before all external arrivals. Departing visitors either complete their itinerary or immediately join the next room's FIFO queue. Transfers at that time join before external arrivals. Once the entire timestamp's events have been handled, admissions fill each room's available capacity. Positive dwell times ensure newly admitted visitors cannot depart at the same timestamp. Departure ties use the stable event insertion sequence; room admissions are iterated in room-id order.

Queues wait outside destination rooms and have unlimited capacity. A visitor waiting for the next room never occupies their previous room. Walking time, hallway geometry, blocked transfers, emergency limits and abandonment are outside this model. It is not a building-safety or crowd-control calculator.

At every snapshot:

`not_arrived + waiting + inside + completed = total_visitors`

Occupancy never exceeds capacity. Queue-minutes are the integral of queue length. Occupied-minutes are the integral of occupancy, and utilization divides that integral by capacity × observation horizon. Observed wait includes unfinished waits truncated at the horizon. `completed_at` appears only for visitors who have finished all stops by the horizon. A visit's `scheduled_exit` may be beyond the horizon; it is a schedule, not an observed completion. Peak queue includes people awaiting same-time admission, even if their wait is zero.

The engine processes departures and admissions at exactly the horizon. A visitor admitted then is reported inside with zero observed occupancy time. Batches after the horizon remain `not_arrived`. Trace exports retain visitor-level detail, while chart snapshots summarize room state after each event time.

## Run locally

Requires Python 3.12 or newer and a modern browser. There are no package downloads, third-party dependencies, API keys, external datasets or network services.

```sh
python3 -m unittest discover -s tests -v
python3 server.py
```

Open http://localhost:4414. To choose another port: `PORT=4514 python3 server.py`. The server listens only on loopback and fails normally if the port is occupied; it does not stop other processes. Stop it with Ctrl-C.

The browser starts with a bundled fictional preset. Edit the JSON and select **Run scenario**. Changing input, loading another preset or attempting an import clears the previous result and disables result export. Save input or export result as JSON to keep your work. Nothing is saved automatically on the server. Presets are in `presets.json`.

## Interface and API

- `GET /api/health`: project identity and health.
- `GET /api/presets`: named synthetic input examples.
- `POST /api/solve`: JSON scenario, maximum 1 MiB. Returns a deterministic JSON result or a 400 validation error. Oversized declared requests receive 413 before their body is read; clients sending the body eagerly can observe a closed upload connection.
- `/`, `/app.js`, `/style.css`: the self-contained browser interface. No other filesystem paths are served.

`engine.py` owns validation and calculations; `server.py` owns the HTTP adapter; `web/` owns editing and visualization; `tests/` contains domain and HTTP tests. Run the engine directly with `from engine import solve` and a decoded scenario object. Inputs are not mutated. Result ordering is deterministic for the same ordered input.

## Boundaries

This is a local planning prototype with bounded inputs, not a deployed multi-user service. There is no authentication, database, collaboration, live integration or automatic persistence. Input import/export is the persistence mechanism. The HTTP server has no job queue or wall-clock cancellation; model bounds and search-node bounds limit a request. Browser cancellation ignores obsolete responses but does not cancel a running server calculation. Browser verification is recorded separately from unit/API test evidence.

## Convenience launchers

From this directory, `./run.sh` starts this project and `./test.sh` runs its native test suite. These scripts change to their own directory, so they also work when invoked by absolute path.

## License

MIT. See `LICENSE`.
