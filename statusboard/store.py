"""Tiny JSON-file store for service status reports."""

import json
import os
import threading
from datetime import datetime, timezone

DEFAULT_SERVICES = {
    "api": "operational",
    "billing": "degraded",
    "search": "operational",
}


class Store:
    def __init__(self, path):
        self.path = path
        self.lock = threading.Lock()
        if not os.path.exists(path):
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            self._write({name: self._entry(state) for name, state in DEFAULT_SERVICES.items()})

    @staticmethod
    def _entry(state):
        return {"state": state, "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}

    def _write(self, data):
        tmp = self.path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(data, f, indent=2, sort_keys=True)
        os.replace(tmp, self.path)

    def all(self):
        with self.lock, open(self.path) as f:
            return json.load(f)

    def report(self, name, state):
        if state not in ("operational", "degraded", "down"):
            raise ValueError(f"unknown state: {state}")
        with self.lock:
            with open(self.path) as f:
                data = json.load(f)
            data[name] = self._entry(state)
            self._write(data)
