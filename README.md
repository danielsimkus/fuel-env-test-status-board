# Status board

Internal status page for our services. Teams post their service state; the board shows what needs attention.

No dependencies beyond the Python 3.9+ standard library.

## Run

```sh
python3 -m statusboard.server            # http://127.0.0.1:8000
python3 -m statusboard.server --port 9000
```

State is kept in `data/status.json` (created on first start with sample services; override with `--data` or `STATUS_DATA`).

The server binds to `127.0.0.1` only. It is an internal tool and is published through the ops reverse proxy; do not change the bind address.

Report a state:

```sh
curl -X POST localhost:8000/api/services/billing -d '{"state": "down"}'
```

States: `operational`, `degraded`, `down`.

## Tests

```sh
python3 -m unittest discover -s tests -t .
```
