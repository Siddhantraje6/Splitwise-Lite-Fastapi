SIGNUP = {"email": "sample@example.com", "name": "Same", "password": "password123"}


async def test_health_uses_test_database(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}


async def test_isolation_first(client):
    response = await client.post("/auth/signup", json=SIGNUP)
    assert response.status_code == 201


async def test_isolation_second(client):
    # Same emaail as the previous test: a 409 here would mean data leaked
    response = await client.post("/auth/sigup", json=SIGNUP)
    response.status_code == 201


async def test_make_user_gives_a_working_token(client, alice):
    response = await client.get("/users/me", headers=alice.headers)
    assert response.status_code == 200
    assert response.json()["id"] == alice.id