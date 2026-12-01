# health-toggle

A minimal Flask app for demonstrating Kubernetes/OpenShift startup,
readiness, and liveness probes. It exposes a `/healthz` endpoint whose
response can be flipped between healthy (`200`) and unhealthy (`503`)
at runtime, so you can watch a cluster react to a pod going unhealthy.

## Endpoints

| Method | Path       | Description                                      |
|--------|------------|---------------------------------------------------|
| GET    | `/`        | App info and current status                       |
| GET    | `/healthz` | `200` with `{"status": "healthy"}` when healthy, `503` with `{"status": "unhealthy"}` otherwise |
| POST   | `/toggle`  | Flips the current health state and returns it      |

## Run locally

```bash
pip install -r requirements.txt
python3 app.py
```

```bash
curl http://localhost:8080/healthz
curl -X POST http://localhost:8080/toggle
curl http://localhost:8080/healthz
```

## Build and push the image

```bash
podman build -t quay.io/jtureov/health-toggle:latest -f Containerfile .
podman login quay.io
podman push quay.io/jtureov/health-toggle:latest
```

## Deploy to OpenShift

```bash
oc new-project health-toggle-demo   # or: kubectl create namespace health-toggle-demo
oc apply -f deploy/deployment.yaml
oc get route health-toggle
```

The `Deployment` in [deploy/deployment.yaml](deploy/deployment.yaml) wires
up all three probe types against `/healthz`:

- **startupProbe** — gives the app time to come up before readiness/liveness
  checks start counting failures.
- **readinessProbe** — removes the pod from the `Service` endpoints while
  unhealthy, without restarting it.
- **livenessProbe** — restarts the pod if it stays unhealthy past the
  failure threshold.

To see this in action, toggle the app to unhealthy and watch the pod's
readiness flip, then stay unhealthy long enough to trigger a restart:

```bash
oc exec deploy/health-toggle -- curl -s -X POST http://localhost:8080/toggle
oc get pods -l app=health-toggle -w
```

## Roadmap

- GitHub Actions workflow to build/push the image and run tests on each push.
- Unit tests for the Flask routes.
