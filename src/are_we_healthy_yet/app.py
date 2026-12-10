#!/usr/bin/env python3
"""Flask app demonstrating independently configurable Kubernetes/OpenShift
startup, readiness, and liveness probes.
"""

import os
import time

from flask import Flask, jsonify

app = Flask(__name__)

START_TIME = time.time()
STARTUP_SECONDS = int(os.environ.get("STARTUP_SECONDS", "60"))


def _bool_env(name, default="true"):
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes")


state = {
    "ready": _bool_env("READY_DEFAULT", "true"),
    "live": _bool_env("LIVE_DEFAULT", "true"),
}


@app.route("/", methods=["GET"])
def index():
    return jsonify(
        {
            "message": "Health toggle demo app",
            "uptime_seconds": round(time.time() - START_TIME, 1),
            "startup_seconds": STARTUP_SECONDS,
            "ready": state["ready"],
            "live": state["live"],
            "endpoints": {
                "GET /startupz": "200 once STARTUP_SECONDS have elapsed since boot, else 503",
                "GET /readyz": "200 when ready, 503 when not",
                "GET /livez": "200 when live, 503 when not",
                "POST /toggle/ready": "flips readiness state",
                "POST /toggle/live": "flips liveness state",
            },
        }
    )


@app.route("/startupz", methods=["GET"])
def startupz():
    elapsed = time.time() - START_TIME
    if elapsed >= STARTUP_SECONDS:
        return jsonify({"status": "started", "elapsed_seconds": round(elapsed, 1)}), 200
    return jsonify({"status": "starting", "elapsed_seconds": round(elapsed, 1)}), 503


@app.route("/readyz", methods=["GET"])
def readyz():
    if state["ready"]:
        return jsonify({"status": "ready"}), 200
    return jsonify({"status": "not ready"}), 503


@app.route("/livez", methods=["GET"])
def livez():
    if state["live"]:
        return jsonify({"status": "live"}), 200
    return jsonify({"status": "not live"}), 503


@app.route("/toggle/ready", methods=["POST"])
def toggle_ready():
    state["ready"] = not state["ready"]
    return jsonify({"ready": state["ready"]})


@app.route("/toggle/live", methods=["POST"])
def toggle_live():
    state["live"] = not state["live"]
    return jsonify({"live": state["live"]})


def main():
    app.run(host="0.0.0.0", port=8080)


if __name__ == "__main__":
    main()
