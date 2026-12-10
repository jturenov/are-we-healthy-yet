from are_we_healthy_yet.app import app


def test_toggle_ready_flips_readyz_status():
    client = app.test_client()

    assert client.get("/readyz").status_code == 200

    client.post("/toggle/ready")
    assert client.get("/readyz").status_code == 503

    client.post("/toggle/ready")
    assert client.get("/readyz").status_code == 200
