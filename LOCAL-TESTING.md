# Local testing (no OpenShift cluster needed)

Personal notes on testing `health-toggle`'s probes without access to a real
OpenShift/Kubernetes cluster. Uses [kind](https://kind.sigs.k8s.io/) backed
by podman (no Docker required) to run a throwaway local cluster.

Why: the `Deploy to OpenShift` section in [README.md](README.md) assumes a
reachable cluster (e.g. `oc login` to a real OpenShift API server). When
there's no cluster handy, `kind` + podman gives the same probe behavior
(readiness pulling a pod out of the Service, liveness restarting it)
without needing one.

## Prerequisites

- `podman` (already used to build the image)
- `kind` (`brew install kind`)
- `kubectl`

## Steps

### 1. Build the image

```bash
podman build -t quay.io/jtureov/health-toggle:latest -f Containerfile .
```

### 2. Create a local kind cluster, using podman as the backend

```bash
export KIND_EXPERIMENTAL_PROVIDER=podman
kind create cluster --name health-toggle
```

### 3. Load the image into the cluster

`kind load docker-image` doesn't reliably see podman's image store, so go
through a tarball instead:

```bash
podman save quay.io/jtureov/health-toggle:latest -o /tmp/health-toggle.tar
export KIND_EXPERIMENTAL_PROVIDER=podman
kind load image-archive /tmp/health-toggle.tar --name health-toggle
rm /tmp/health-toggle.tar
```

### 4. Apply a kind-compatible manifest

`deploy/deployment.yaml` includes an OpenShift-only `Route`, which kind's
vanilla Kubernetes API doesn't recognize. For local testing, apply just the
`Deployment` + `Service`, with `imagePullPolicy: Never` so it uses the
image already loaded into the cluster instead of pulling from quay.io.

Save as e.g. `/tmp/health-toggle-kind.yaml`:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: health-toggle
  labels:
    app: health-toggle
spec:
  replicas: 1
  selector:
    matchLabels:
      app: health-toggle
  template:
    metadata:
      labels:
        app: health-toggle
    spec:
      containers:
        - name: health-toggle
          image: quay.io/jtureov/health-toggle:latest
          imagePullPolicy: Never
          ports:
            - containerPort: 8080
          startupProbe:
            httpGet: { path: /healthz, port: 8080 }
            failureThreshold: 30
            periodSeconds: 2
          readinessProbe:
            httpGet: { path: /healthz, port: 8080 }
            periodSeconds: 5
            failureThreshold: 3
          livenessProbe:
            httpGet: { path: /healthz, port: 8080 }
            periodSeconds: 5
            failureThreshold: 3
---
apiVersion: v1
kind: Service
metadata:
  name: health-toggle
spec:
  selector:
    app: health-toggle
  ports:
    - port: 8080
      targetPort: 8080
```

Apply it:

```bash
kubectl --context kind-health-toggle apply -f /tmp/health-toggle-kind.yaml
kubectl --context kind-health-toggle get pods -l app=health-toggle
```

Pod should reach `1/1 Running` within a few seconds.

### 5. Port-forward to reach the app

```bash
kubectl --context kind-health-toggle port-forward svc/health-toggle 8080:8080
```

Leave this running; use a second terminal for the next step.

### 6. Exercise the probes

```bash
curl http://localhost:8080/healthz
curl -X POST http://localhost:8080/toggle
curl http://localhost:8080/healthz
```

Watch the pod react:

```bash
kubectl --context kind-health-toggle get pods -l app=health-toggle -w
```

What to expect:

- **Readiness**: after `periodSeconds: 5` x `failureThreshold: 3` (~15s) of
  unhealthy responses, `READY` flips from `1/1` to `0/1` while `STATUS`
  stays `Running` — the pod is removed from the Service's endpoints but
  not killed.
- **Liveness**: once it's been unhealthy long enough to also fail the
  liveness probe's threshold, `RESTARTS` increments and the pod goes back
  to `1/1 Running`.

Confirmed working: pod flipped to `0/1` at ~43s after toggling, then
restarted (`RESTARTS: 1`) at ~72s.

### 7. Clean up

```bash
kind delete cluster --name health-toggle
```

## Notes / gotchas

- `kind`'s podman support is "experimental" (`KIND_EXPERIMENTAL_PROVIDER=podman`)
  but worked fine here.
- `kind load docker-image` failed with `image ... not present locally` even
  though `podman images` showed it — use `kind load image-archive` via
  `podman save` instead.
- This local setup intentionally skips the `Route` object from
  `deploy/deployment.yaml` — that's OpenShift-specific and has no meaning
  on a vanilla kind cluster. The real deploy target is still OpenShift; see
  [README.md](README.md) for that.
