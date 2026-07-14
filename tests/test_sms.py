def test_send_sms_success(client, auth_headers):
    resp = client.post(
        "/api/v1/sms/send",
        json={"recipient": "+2348012345678", "message": "Hello from NCE tests"},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "sent"
    assert data["provider"] == "mediatel"
    assert data["provider_message_id"] is not None


def test_send_sms_provider_failure_path(client, auth_headers):
    # Mock provider deliberately fails numbers that look like "0000..."
    resp = client.post(
        "/api/v1/sms/send",
        json={"recipient": "+00001234567", "message": "should fail"},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "failed"
    assert data["error_message"] is not None


def test_send_sms_invalid_recipient_rejected(client, auth_headers):
    resp = client.post(
        "/api/v1/sms/send",
        json={"recipient": "not-a-number", "message": "hi"},
        headers=auth_headers,
    )
    assert resp.status_code == 422


def test_send_sms_requires_api_key(client):
    resp = client.post(
        "/api/v1/sms/send",
        json={"recipient": "+2348012345678", "message": "hi"},
    )
    assert resp.status_code == 401


def test_get_message_and_list_history(client, auth_headers):
    send_resp = client.post(
        "/api/v1/sms/send",
        json={"recipient": "+2348011112222", "message": "history check"},
        headers=auth_headers,
    )
    message_id = send_resp.json()["message_id"]

    get_resp = client.get(f"/api/v1/sms/messages/{message_id}", headers=auth_headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["recipient"] == "+2348011112222"

    list_resp = client.get("/api/v1/sms/messages", headers=auth_headers)
    assert list_resp.status_code == 200
    assert len(list_resp.json()) >= 1


def test_get_nonexistent_message_404(client, auth_headers):
    resp = client.get("/api/v1/sms/messages/does-not-exist", headers=auth_headers)
    assert resp.status_code == 404
