import io
import json

import pytest
from docx import Document

from app.main import app
from app.resume.guard import FabricationGuard
from app.resume.privacy import redact_contacts
from app.resume.routes import get_language_model
from app.resume.schemas import Fix

RESUME = """Asha Rao
asha@example.com | +91 98765 43210
Summary
Backend developer who builds web services.
Experience
Software Engineer, Acme, 2021 - 2024
- Worked on the billing service written in Python and Flask.
- Reduced report time by 30% using SQL tuning.
Skills
Python, Flask, SQL, Git
Education
B.Tech Computer Science, 2021
"""


def review_json(**changes):
    body = {
        "is_resume": True,
        "categories": {"formatting": 80, "structure": 70, "impact": 50, "clarity": 90, "keywords": 60},
        "summary": "Solid base.",
        "strengths": ["Clear sections"],
        "fixes": [
            {"section": "Experience", "issue": "Weak verb", "fix": "Start with an action verb",
             "priority": "Low", "before": None, "after": None},
            {"section": "Experience", "issue": "No outcome", "fix": "State the result",
             "priority": "High",
             "before": "Worked on the billing service written in Python and Flask.",
             "after": "Built the billing service in Python and Flask, used by [number] customers."},
        ],
    }
    body.update(changes)
    return json.dumps(body)


@pytest.fixture
def api(client, groq):
    app.dependency_overrides[get_language_model] = lambda: groq
    return client


def upload(api, data=RESUME.encode(), name="resume.txt"):
    return api.post("/api/v1/resume/review", files={"file": (name, data)})


def docx_bytes(text):
    doc, out = Document(), io.BytesIO()
    for line in text.splitlines():
        doc.add_paragraph(line)
    doc.save(out)
    return out.getvalue()


def pdf_bytes(text):
    """A minimal one-page text PDF."""
    lines = "".join(f"({l.replace('(', '').replace(')', '')}) Tj T* " for l in text.splitlines())
    stream = f"BT /F1 10 Tf 14 TL 40 800 Td {lines}ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    pdf, offsets = b"%PDF-1.4\n", []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += b"%d 0 obj\n%s\nendobj\n" % (i, obj)
    xref = len(pdf)
    pdf += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    pdf += b"".join(b"%010d 00000 n \n" % o for o in offsets)
    pdf += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % (len(objects) + 1, xref)
    return pdf


@pytest.mark.parametrize(
    "name,data", [("a.txt", RESUME.encode()), ("a.docx", docx_bytes(RESUME)), ("a.PDF", pdf_bytes(RESUME))]
)
def test_review_each_format(api, groq, name, data):
    groq.replies = [review_json()]
    r = upload(api, data, name)
    assert r.status_code == 200, r.json()
    body = r.json()
    assert body["ats_score"] == 69  # weighted by the server
    assert [f["priority"] for f in body["fixes"]] == ["High", "Low"]
    assert body["fixes"][0]["after"].startswith("Built the billing service")


@pytest.mark.parametrize(
    "name,data,status,code",
    [
        ("a.exe", b"x" * 500, 415, "unsupported_file"),
        ("a.txt", b"x" * (2 * 1024 * 1024 + 1), 413, "file_too_large"),
        ("a.txt", b"too short", 422, "resume_unreadable"),
        ("a.txt", b"word " * 4000, 422, "resume_unreadable"),
        ("a.pdf", b"not a pdf at all" * 40, 422, "resume_unreadable"),
    ],
)
def test_bad_files_never_reach_the_model(api, groq, name, data, status, code):
    r = upload(api, data, name)
    assert r.status_code == status and r.json()["error"]["code"] == code
    assert groq.calls == 0


def test_not_a_resume(api, groq):
    groq.replies = [review_json(is_resume=False)]
    assert upload(api).json()["error"]["code"] == "not_a_resume"


def test_invalid_reply_is_retried_then_fails(api, groq):
    groq.replies = ["nope", review_json()]
    assert upload(api).status_code == 200
    groq.replies = ["nope", "{}"]
    r = upload(api)
    assert r.status_code == 502 and r.json()["error"]["code"] == "review_invalid"


def fix(**kw):
    return Fix(**{"section": "s", "issue": "i", "fix": "f", "priority": "High", **kw})


def test_guard_drops_suggestions_to_add_missing_skills():
    guard = FabricationGuard(RESUME)
    assert guard.clean([fix(fix="Add Docker and Kubernetes to your skills")]) == []
    assert len(guard.clean([fix(fix="List Python and Flask first")])) == 1


@pytest.mark.parametrize(
    "rewrite",
    [
        "Built billing on AWS with Python.",           # new skill
        "Cut report time by 75% with SQL tuning.",     # new number
        "Led the billing service at Globex.",          # new company
        "Built billing using RabbitMQ and Python.",    # new tool outside the list
    ],
)
def test_guard_removes_rewrites_that_invent_facts(rewrite):
    before = "Reduced report time by 30% using SQL tuning."
    cleaned = FabricationGuard(RESUME).clean([fix(before=before, after=rewrite)])
    assert cleaned[0].after is None and cleaned[0].before == before


def test_guard_keeps_honest_rewrites_and_rejects_fake_quotes():
    guard = FabricationGuard(RESUME)
    good = "Cut report time by 30% through SQL tuning for [number] users."
    assert guard.clean([fix(before="Reduced report time by 30% using SQL tuning.", after=good)])[0].after == good
    assert guard.clean([fix(before="Managed a team", after="Led a team")])[0].before is None


def test_contacts_are_redacted_before_leaving_the_server():
    text = redact_contacts(RESUME)
    assert "asha@" not in text and "98765" not in text
    assert "[EMAIL]" in text and "[PHONE]" in text and "2021 - 2024" in text


def test_guard_drops_rewrites_that_change_nothing():
    guard = FabricationGuard(RESUME)
    line = "Reduced report time by 30% using SQL tuning."
    assert guard.clean([fix(before=f"- {line}", after=line)]) == []
    assert len(guard.clean([fix(before="2021 - 2024", after="2021 – 2024")])) == 1
