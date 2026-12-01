#!/usr/bin/env python3
"""Minimal Flask app that toggles between healthy and unhealthy states.

Used to demonstrate how Kubernetes/OpenShift startup, readiness, and
liveness probes react when an application's health check starts failing.
"""

from flask import Flask, jsonify

app = Flask(__name__)

state = {"healthy": True}


@app.route("/", methods=["GET"])
def index():
    return jsonify(
        {
            "message": "Health toggle demo app",
            "status": "healthy" if state["healthy"] else "unhealthy",
            "endpoints": {
                "GET /healthz": "returns 200 when healthy, 503 when unhealthy",
                "POST /toggle": "flips the current health state",
            },
        }
    )


@app.route("/healthz", methods=["GET"])
def healthz():
    if state["healthy"]:
        return jsonify({"status": "healthy"}), 200
    return jsonify({"status": "unhealthy"}), 503


@app.route("/toggle", methods=["POST"])
def toggle():
    state["healthy"] = not state["healthy"]
    return jsonify({"status": "healthy" if state["healthy"] else "unhealthy"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
