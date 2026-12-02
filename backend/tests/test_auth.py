def test_logout_ends_the_session(client, world):
    assert client.post("/api/auth/dev-login", json={"user_id": world.teacher.id}).status_code == 200
    assert client.get("/api/auth/me").status_code == 200

    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/auth/me").status_code == 401
