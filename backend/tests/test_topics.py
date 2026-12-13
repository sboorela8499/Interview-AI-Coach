import json

from app.services.question_bank import DATA_FILE


def test_topics(client):
    r = client.get("/api/v1/topics")
    assert r.status_code == 200
    body = r.json()
    assert body["topics"] == ["Python", "SQL", "Java", "DSA", "System Design"]
    assert body["difficulties"] == ["Easy", "Medium", "Hard"]
    assert body["questions_per_interview"] == 6


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_bank_has_ten_per_cell():
    data = json.load(open(DATA_FILE))
    for topic, levels in data.items():
        assert set(levels) == {"Easy", "Medium", "Hard"}
        for level, qs in levels.items():
            assert len(qs) == 10 and len({q[0] for q in qs}) == 10, (topic, level)
            if topic != "DSA":
                assert all(len(set(q[1])) == 4 for q in qs), (topic, level)
