def test_register_and_login(client):
    response = client.post("/api/register", json={"username": "nick", "password": "geheim123"})
    assert response.status_code == 201

    response = client.post("/api/login", json={"username": "nick", "password": "geheim123"})
    assert response.status_code == 200
    assert "token" in response.get_json()

def test_workouts_without_token(client):
    response = client.get("/api/workouts")
    assert response.status_code == 401

def test_add_and_list_workout(client, auth_header):
    response = client.post("/api/workouts", headers=auth_header,
                           json={"date": "25-12-2026", "exercise": "Squat",
                                 "sets": 3, "reps": 5, "weight": 60})
    assert response.status_code == 201
    # nu zelf: GET /api/workouts met dezelfde header
    response = client.get("/api/workouts", headers=auth_header)
    # controleer dat het antwoord 200 is en dat er precies 1 workout in de lijst staat
    assert response.status_code == 200
    assert len(response.get_json()) == 1

def test_other_user_cannot_see_workout(client, auth_header):
    client.post("/api/workouts", headers=auth_header,
                json={"date": "25-12-2026", "exercise": "Squat",
                      "sets": 3, "reps": 5, "weight": 60})
    workout_id = client.get("/api/workouts", headers=auth_header).get_json()[0]["id"]

    client.post("/api/register", json={"username": "other", "password": "geheim123"})
    response = client.post("/api/login", json={"username": "other", "password": "geheim123"})
    other_header = {"Authorization": f"Bearer {response.get_json()['token']}"}

    response = client.get(f"/api/workouts/{workout_id}", headers=other_header)
    assert response.status_code == 404

def test_register_disabled(client, monkeypatch):
    monkeypatch.setenv("ALLOW_REGISTRATION", "false")
    response = client.post("/api/register", json={"username": "x", "password": "geheim123"})
    assert response.status_code == 403