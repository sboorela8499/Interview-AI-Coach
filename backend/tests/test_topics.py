def test_topics(client):
    body = client.get("/api/v1/topics").json()
    assert body["topics"] == ["Python", "SQL", "Java", "DSA", "System Design"]
    assert body["difficulties"] == ["Easy", "Medium", "Hard"]
    assert body["questions_per_interview"] == 6


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}
