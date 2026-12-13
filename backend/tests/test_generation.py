import json

from app.core.errors import model_busy
from tests.conftest import coding_json, mcq_json


def start(client, topic="Python"):
    return client.post("/api/v1/interviews", json={"topic": topic, "difficulty": "Easy"})


def test_questions_come_from_the_model(client, groq):
    body = start(client).json()
    assert len(body["questions"]) == 6 and len(groq.question_prompts) == 1
    assert "Python" in groq.question_prompts[0]


def test_earlier_questions_are_not_repeated(client, groq):
    first = start(client).json()["questions"][0]["text"]
    start(client)
    assert first in groq.question_prompts[1]


def test_coding_starter_code(client):
    starter = start(client, "DSA").json()["question"]["starter"]
    assert starter["python"].startswith("def add_all(input_nums):")
    assert starter["javascript"].startswith("function addAll(inputNums)")
    assert "public int addAll(int[] inputNums) {" in starter["java"]


def test_bad_output_is_retried(client, groq):
    groq.question_replies = ["not json", mcq_json()]
    assert start(client).status_code == 201
    assert len(groq.question_prompts) == 2


def test_two_bad_outputs_give_502_and_no_session(client, groq):
    duplicate = json.loads(mcq_json())
    duplicate["questions"][0]["wrong_answers"][0] = duplicate["questions"][0]["correct_answer"]
    groq.question_replies = [mcq_json(3), json.dumps(duplicate)]
    r = start(client)
    assert r.status_code == 502 and r.json()["error"]["code"] == "questions_invalid"
    assert client.get("/api/v1/sessions").json() == []


def test_unsafe_function_name_rejected(client, groq):
    bad = json.loads(coding_json())
    bad["questions"][0]["function_name"] = "x(); evil"
    groq.question_replies = [json.dumps(bad), json.dumps(bad)]
    assert start(client, "DSA").status_code == 502


def test_busy_model(client, groq):
    groq.question_replies = [model_busy()]
    r = start(client)
    assert r.status_code == 503 and r.json()["error"]["code"] == "model_busy"


def test_code_fences_are_removed_and_indentation_kept(client, groq):
    data = json.loads(mcq_json())
    data["questions"][0]["question"] = "What prints?\n```python\nif True:\n    print(1)\n```"
    data["questions"][0]["wrong_answers"][0] = "`None`"
    groq.question_replies = [json.dumps(data)]
    question = start(client).json()["questions"][0]
    assert question["text"] == "What prints?\nif True:\n    print(1)"
    assert "None" in question["options"]


def test_question_listing_its_own_options_is_rejected(client, groq):
    data = json.loads(mcq_json())
    data["questions"][0]["question"] = "Which is true?\n\nA) one\nB) two"
    groq.question_replies = [json.dumps(data), mcq_json()]
    assert start(client).status_code == 201
    assert len(groq.question_prompts) == 2
