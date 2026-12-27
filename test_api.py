def test_register_and_login(client):
    response = client.post("/api/register", json={"username": "nick", "password": "geheim123"})
    assert response.status_code == 201

    response = client.post("/api/login", json={"username": "nick", "password": "geheim123"})
    assert response.status_code == 200
    assert "token" in response.get_json()