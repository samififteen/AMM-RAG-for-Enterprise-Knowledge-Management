import io

from tests.fixtures import valid_pdf_bytes


def _upload(client, headers, filename, content, content_type="application/pdf"):
    return client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": (filename, io.BytesIO(content), content_type)},
    )


def test_chat_query_requires_auth(client):
    resp = client.post("/api/chat/query", json={"query": "hello"})
    assert resp.status_code == 401


# ---- baseline pipeline (Phase 7) — explicitly requested ----

def test_baseline_pipeline_creates_a_new_conversation_and_answers(client, register_user):
    headers, _ = register_user("chat_baseline_basic@example.com")
    _upload(client, headers, "leave.pdf", valid_pdf_bytes(["Employees get twenty five days of annual leave."]))

    resp = client.post("/api/chat/query", headers=headers,
                        json={"query": "How much annual leave?", "pipeline": "baseline"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["pipeline"] == "baseline"
    assert body["conversation_id"]
    assert body["message"]["role"] == "assistant"
    assert body["message"]["pipeline"] == "baseline"
    assert len(body["message"]["citations"]) >= 1
    assert body["message"]["citations"][0]["file_name"] == "leave.pdf"
    assert "template provider" in body["message"]["content"].lower()
    assert isinstance(body["latency_ms"], int)
    # the baseline never verifies evidence — no explanation payload
    assert body["explanation"] is None


def test_baseline_query_log_is_recorded(client, register_user, db_session):
    from sqlalchemy import select
    from app.models.logs import QueryLog

    headers, _ = register_user("chat_baseline_querylog@example.com")
    client.post("/api/chat/query", headers=headers,
                json={"query": "does baseline get logged", "pipeline": "baseline"})

    db_session.expire_all()
    logs = db_session.scalars(
        select(QueryLog).where(QueryLog.query_text == "does baseline get logged")
    ).all()
    assert len(logs) == 1
    assert logs[0].pipeline == "baseline"
    assert logs[0].status == "completed"
    assert logs[0].latency_ms is not None
    # the baseline doesn't populate intent/confidence — that's amm_rag's job
    assert logs[0].intent is None
    assert logs[0].confidence_score is None


# ---- amm_rag pipeline (Phase 8-10, 13) — the default ----

def test_amm_rag_with_strong_corroborating_evidence_generates_an_answer(client, register_user):
    headers, _ = register_user("chat_amm_strong@example.com")
    # three documents with closely-matching wording — enough word overlap
    # for the offline local_hash provider to score them as strongly
    # agreeing, which is what should push this past the confidence
    # threshold into an actual generated answer (see app/agents/verification.py)
    texts = [
        "Employees are entitled to twenty five days annual leave per year.",
        "Annual leave entitlement for all employees is twenty five days per year.",
        "The company grants twenty five days of annual leave to every employee each year.",
    ]
    for i, text in enumerate(texts):
        _upload(client, headers, f"policy_{i}.pdf", valid_pdf_bytes([text]))

    resp = client.post("/api/chat/query", headers=headers,
                        json={"query": "How many days of annual leave do employees get per year?"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["pipeline"] == "amm_rag"
    assert body["explanation"] is not None
    assert body["explanation"]["evidence_quality"] in ("medium", "high")
    assert body["explanation"]["num_supporting_sources"] >= 2
    assert body["explanation"]["intent"] == "policy_lookup"
    assert len(body["message"]["citations"]) >= 2
    assert body["message"]["confidence_score"] == body["explanation"]["confidence_score"]
    assert "template provider" in body["message"]["content"].lower()
    assert body["agent_trace"] is not None
    agent_names = {step["agent"] for step in body["agent_trace"]}
    assert "query_understanding" in agent_names
    assert "response_generation" in agent_names


def test_amm_rag_with_no_evidence_returns_honest_fallback_without_calling_llm(client, register_user):
    headers, _ = register_user("chat_amm_no_evidence@example.com")
    resp = client.post("/api/chat/query", headers=headers, json={"query": "anything at all with no documents"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["explanation"]["evidence_quality"] == "low"
    assert body["message"]["citations"] == []
    assert "insufficient evidence" in body["message"]["content"].lower()
    # the safe-fallback path never calls the LLM — the template marker
    # that a real generation attempt would include must be absent
    assert "template provider" not in body["message"]["content"].lower()
    assert "no matching evidence" in body["explanation"]["verification_reason"].lower()


def test_amm_rag_query_log_and_verification_result_are_recorded(client, register_user, db_session):
    from sqlalchemy import select
    from app.models.logs import AgentExecution, QueryLog, VerificationResult

    headers, _ = register_user("chat_amm_querylog@example.com")
    _upload(client, headers, "remote.pdf", valid_pdf_bytes(["Remote work is allowed three days per week."]))
    client.post("/api/chat/query", headers=headers, json={"query": "remote work days per week"})

    db_session.expire_all()
    log = db_session.scalar(
        select(QueryLog).where(QueryLog.query_text == "remote work days per week")
    )
    assert log is not None
    assert log.pipeline == "amm_rag"
    assert log.status == "completed"
    assert log.intent is not None
    assert log.required_modalities == ["text"]
    assert log.confidence_score is not None

    verification = db_session.scalar(
        select(VerificationResult).where(VerificationResult.query_log_id == log.id)
    )
    assert verification is not None
    assert verification.evidence_quality in ("low", "medium", "high")

    executions = db_session.scalars(
        select(AgentExecution).where(AgentExecution.query_log_id == log.id)
    ).all()
    agent_names = {e.agent_name for e in executions}
    assert "query_understanding" in agent_names
    assert "modality_selection" in agent_names
    assert "adaptive_retrieval" in agent_names
    assert "evidence_verification" in agent_names
    assert "explainability" in agent_names


def test_amm_rag_discloses_contradictions_between_conflicting_documents(client, register_user):
    """
    Spec section 9's own example, end to end through the real API: two
    documents disagree on a number, and the system must say so rather
    than confidently (and silently) picking one.
    """
    headers, _ = register_user("chat_contradiction@example.com")
    _upload(client, headers, "policy_2023.pdf",
            valid_pdf_bytes(["Employees are entitled to 20 days of annual leave per year."]))
    _upload(client, headers, "policy_2024.pdf",
            valid_pdf_bytes(["The annual leave entitlement for employees is 15 days per year."]))

    resp = client.post("/api/chat/query", headers=headers,
                        json={"query": "How many days of annual leave do employees get per year?"})
    assert resp.status_code == 200
    body = resp.json()

    assert len(body["explanation"]["contradictions"]) >= 1
    contradiction_text = body["explanation"]["contradictions"][0]
    assert "policy_2023.pdf" in contradiction_text
    assert "policy_2024.pdf" in contradiction_text

    # the conflict must be disclosed in the actual answer text, whichever
    # path (response generation or safe fallback) produced it
    answer = body["message"]["content"].lower()
    assert "conflict" in answer or "policy_2023.pdf" in body["message"]["content"]


def test_amm_rag_distinguishes_infra_failure_from_genuine_zero_evidence(client, register_user):
    """
    A retrieval infrastructure failure (Qdrant/embedding unreachable)
    must never be presented as "no evidence was found" — that would
    misrepresent an outage as a finding about the knowledge base. Force
    this by pointing the embedding provider at an unknown name for the
    duration of one request.
    """
    from app.core.config import get_settings

    headers, _ = register_user("chat_amm_infra_failure@example.com")
    settings = get_settings()
    original = settings.EMBEDDING_PROVIDER
    settings.EMBEDDING_PROVIDER = "does_not_exist"
    try:
        resp = client.post("/api/chat/query", headers=headers, json={"query": "anything"})
    finally:
        settings.EMBEDDING_PROVIDER = original

    assert resp.status_code == 200
    body = resp.json()
    assert "temporarily unavailable" in body["message"]["content"].lower()
    assert "insufficient evidence" not in body["message"]["content"].lower()
    assert "could not run" in body["explanation"]["verification_reason"].lower()


def test_amm_rag_never_returns_another_users_document_content(client, register_user):
    headers_a, _ = register_user("chat_amm_secure_a@example.com")
    headers_b, _ = register_user("chat_amm_secure_b@example.com")

    _upload(client, headers_a, "confidential.pdf",
            valid_pdf_bytes(["The acquisition target is codenamed Project Falcon."]))
    _upload(client, headers_b, "unrelated.pdf", valid_pdf_bytes(["The office plants need watering."]))

    resp = client.post("/api/chat/query", headers=headers_b,
                        json={"query": "acquisition target Project Falcon"})
    assert resp.status_code == 200
    file_names = {c["file_name"] for c in resp.json()["message"]["citations"]}
    assert "confidential.pdf" not in file_names


# ---- conversation persistence (shared by both pipelines) ----

def test_chat_query_continues_an_existing_conversation(client, register_user):
    headers, _ = register_user("chat_continue@example.com")
    _upload(client, headers, "remote2.pdf", valid_pdf_bytes(["Remote work is allowed three days per week."]))

    first = client.post("/api/chat/query", headers=headers,
                         json={"query": "remote work policy", "pipeline": "baseline"})
    conversation_id = first.json()["conversation_id"]

    second = client.post(
        "/api/chat/query",
        headers=headers,
        json={"query": "and how many days exactly?", "conversation_id": conversation_id, "pipeline": "baseline"},
    )
    assert second.status_code == 200
    assert second.json()["conversation_id"] == conversation_id

    detail = client.get(f"/api/chat/conversations/{conversation_id}", headers=headers)
    assert detail.status_code == 200
    messages = detail.json()["messages"]
    assert len(messages) == 4
    assert [m["role"] for m in messages] == ["user", "assistant", "user", "assistant"]
    assert messages[0]["content"] == "remote work policy"
    assert messages[2]["content"] == "and how many days exactly?"


def test_conversation_not_visible_to_another_user(client, register_user):
    headers_a, _ = register_user("chat_owner@example.com")
    headers_b, _ = register_user("chat_stranger@example.com")

    resp = client.post("/api/chat/query", headers=headers_a, json={"query": "private question"})
    conversation_id = resp.json()["conversation_id"]

    forbidden = client.get(f"/api/chat/conversations/{conversation_id}", headers=headers_b)
    assert forbidden.status_code == 404

    continuing_forbidden = client.post(
        "/api/chat/query",
        headers=headers_b,
        json={"query": "trying to hijack", "conversation_id": conversation_id},
    )
    assert continuing_forbidden.status_code == 404


def test_list_conversations_only_shows_own(client, register_user):
    headers_a, _ = register_user("chat_list_a@example.com")
    headers_b, _ = register_user("chat_list_b@example.com")

    client.post("/api/chat/query", headers=headers_a, json={"query": "question from a"})
    client.post("/api/chat/query", headers=headers_b, json={"query": "question from b"})

    resp = client.get("/api/chat/conversations", headers=headers_a)
    assert resp.status_code == 200
    titles = [c["title"] for c in resp.json()]
    assert "question from a" in titles
    assert "question from b" not in titles


def test_delete_conversation_removes_it_and_its_messages(client, register_user, db_session):
    import uuid as uuid_mod

    from sqlalchemy import select

    from app.models.chat import Conversation, Message

    headers, _ = register_user("chat_delete_owner@example.com")
    resp = client.post("/api/chat/query", headers=headers, json={"query": "how much leave?"})
    conversation_id = resp.json()["conversation_id"]

    before = client.get("/api/chat/conversations", headers=headers).json()
    assert any(c["id"] == conversation_id for c in before)

    deleted = client.delete(f"/api/chat/conversations/{conversation_id}", headers=headers)
    assert deleted.status_code == 204

    # gone from the caller's list
    after = client.get("/api/chat/conversations", headers=headers).json()
    assert not any(c["id"] == conversation_id for c in after)

    # ...and so are its messages (ORM cascade on Conversation.messages)
    raw_id = uuid_mod.UUID(conversation_id)
    db_session.expire_all()
    assert db_session.get(Conversation, raw_id) is None
    leftover = db_session.scalars(select(Message).where(Message.conversation_id == raw_id)).all()
    assert leftover == []

    # deleting it twice is a clean 404, not a crash
    assert client.delete(f"/api/chat/conversations/{conversation_id}", headers=headers).status_code == 404


def test_delete_conversation_is_invisible_to_other_users(client, register_user, db_session):
    from app.models.chat import Conversation

    headers_owner, _ = register_user("chat_delete_private@example.com")
    headers_stranger, _ = register_user("chat_delete_stranger@example.com")

    resp = client.post("/api/chat/query", headers=headers_owner, json={"query": "private question"})
    conversation_id = resp.json()["conversation_id"]

    # 404 rather than 403 — a stranger must not learn this conversation exists
    denied = client.delete(f"/api/chat/conversations/{conversation_id}", headers=headers_stranger)
    assert denied.status_code == 404

    # the failed attempt must not have deleted anything
    db_session.expire_all()
    assert db_session.get(Conversation, __import__("uuid").UUID(conversation_id)) is not None
    assert client.get(f"/api/chat/conversations/{conversation_id}", headers=headers_owner).status_code == 200


# ---- Explain button (LLM-written explanation of a stored answer) ----

def test_explain_returns_an_explanation_for_an_assistant_message(client, register_user):
    headers, _ = register_user("explain_basic@example.com")
    _upload(client, headers, "leave.pdf", valid_pdf_bytes(["Employees get twenty five days of annual leave."]))
    resp = client.post("/api/chat/query", headers=headers,
                       json={"query": "How much annual leave?", "pipeline": "baseline"})
    message_id = resp.json()["message"]["id"]

    resp = client.post(f"/api/chat/messages/{message_id}/explain", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["message_id"] == message_id
    assert body["explanation"]
    # conftest pins the offline template provider for tests — a real
    # provider name, so nothing ever claims a model that didn't run
    assert body["model"] == "template"
    assert body["fallback"] is False


def test_explain_finds_the_question_from_history(client, register_user):
    headers, _ = register_user("explain_history@example.com")
    resp = client.post("/api/chat/query", headers=headers,
                       json={"query": "first question", "pipeline": "baseline"})
    conversation_id = resp.json()["conversation_id"]
    resp = client.post("/api/chat/query", headers=headers,
                       json={"query": "second question", "conversation_id": conversation_id,
                             "pipeline": "baseline"})
    assistant_id = resp.json()["message"]["id"]

    # the endpoint gets the question from the persisted thread — no
    # request state — so it works for messages loaded after a reload
    detail = client.get(f"/api/chat/conversations/{conversation_id}", headers=headers).json()
    assert any(m["id"] == assistant_id for m in detail["messages"])

    resp = client.post(f"/api/chat/messages/{assistant_id}/explain", headers=headers)
    assert resp.status_code == 200, resp.text


def test_explain_rejects_user_messages_and_unknown_ids(client, register_user):
    headers, _ = register_user("explain_edges@example.com")
    resp = client.post("/api/chat/query", headers=headers,
                       json={"query": "a question", "pipeline": "baseline"})
    conversation_id = resp.json()["conversation_id"]
    detail = client.get(f"/api/chat/conversations/{conversation_id}", headers=headers).json()
    user_message_id = next(m["id"] for m in detail["messages"] if m["role"] == "user")

    # explaining your own question is nonsense — a clear 400, not a 500
    assert client.post(f"/api/chat/messages/{user_message_id}/explain", headers=headers).status_code == 400
    # and a nonexistent id is a clean 404 (uuid parsed before lookup)
    missing = client.post("/api/chat/messages/00000000-0000-0000-0000-000000000000/explain", headers=headers)
    assert missing.status_code == 404


def test_explain_is_invisible_to_other_users(client, register_user):
    headers_owner, _ = register_user("explain_owner@example.com")
    headers_stranger, _ = register_user("explain_stranger@example.com")

    resp = client.post("/api/chat/query", headers=headers_owner,
                       json={"query": "private question", "pipeline": "baseline"})
    message_id = resp.json()["message"]["id"]

    # 404, same as conversation reads — a stranger must not learn the
    # message exists, let alone read what was asked
    denied = client.post(f"/api/chat/messages/{message_id}/explain", headers=headers_stranger)
    assert denied.status_code == 404


def test_explain_falls_back_honestly_when_no_model_is_reachable(client, register_user, monkeypatch):
    from app.api import chat as chat_api
    from app.services.llm.base import LLMProviderError

    class OfflineProvider:
        def generate(self, prompt, system=None, max_tokens=512, temperature=0.2):
            raise LLMProviderError("Could not reach Ollama at http://localhost:11434")

        def name(self):
            return "ollama:llama3.1"

    monkeypatch.setattr(chat_api, "get_llm_provider", lambda: OfflineProvider())

    headers, _ = register_user("explain_offline@example.com")
    _upload(client, headers, "leave.pdf", valid_pdf_bytes(["Employees get twenty five days of annual leave."]))
    resp = client.post("/api/chat/query", headers=headers,
                       json={"query": "How much annual leave?", "pipeline": "baseline"})
    message_id = resp.json()["message"]["id"]

    resp = client.post(f"/api/chat/messages/{message_id}/explain", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    # still 200 — the button always answers — but never pretends a
    # model wrote it: no model name, fallback flagged, structural text
    assert body["fallback"] is True
    assert body["model"] is None
    assert "language model could not be reached" in body["explanation"]
    assert "leave.pdf" in body["explanation"]
