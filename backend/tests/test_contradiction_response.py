from app.agents.response_generation import _build_prompt, response_generation_node, safe_fallback_node
from app.core.config import get_settings


def test_build_prompt_without_contradictions_has_no_warning_block():
    prompt = _build_prompt("How much leave?", [{"file_name": "a.pdf", "content": "20 days leave."}], [])
    assert "CONTRADICTIONS DETECTED" not in prompt


def test_build_prompt_includes_contradiction_warning_block():
    results = [{"file_name": "a.pdf", "content": "20 days leave."}]
    contradictions = ["a.pdf says 20 days while b.pdf says 15 days"]
    prompt = _build_prompt("How much leave?", results, contradictions)
    assert "CONTRADICTIONS DETECTED" in prompt
    assert "a.pdf says 20 days while b.pdf says 15 days" in prompt
    assert "You MUST explicitly mention this conflict" in prompt


def test_response_generation_node_passes_contradictions_through_to_template_provider():
    settings = get_settings()
    original = settings.LLM_PROVIDER
    settings.LLM_PROVIDER = "template"
    try:
        state = {
            "query": "How much annual leave?",
            "retrieved_results": [
                {"chunk_id": "c1", "document_id": "doc-a", "file_name": "a.pdf", "content": "20 days leave.",
                 "score": 0.9, "page_number": None, "section": None, "slide_number": None,
                 "sheet_name": None, "cell_range": None},
            ],
            "contradictions": ["a.pdf says 20 days while b.pdf says 15 days"],
        }
        result = response_generation_node(state)
    finally:
        settings.LLM_PROVIDER = original

    assert "conflict" in result["final_answer"].lower()
    assert "a.pdf says 20 days while b.pdf says 15 days" in result["final_answer"]
    assert "contradiction" in result["agent_trace"][0]["summary"].lower()


def test_safe_fallback_discloses_contradictions_when_present():
    state = {"contradictions": ["a.pdf says 20 days while b.pdf says 15 days"]}
    result = safe_fallback_node(state)
    assert "a.pdf says 20 days while b.pdf says 15 days" in result["final_answer"]
    assert "conflict" in result["final_answer"].lower()


def test_safe_fallback_uses_generic_message_without_contradictions():
    state = {"contradictions": []}
    result = safe_fallback_node(state)
    assert "insufficient evidence" in result["final_answer"].lower()


def test_safe_fallback_prioritizes_infra_error_over_contradictions():
    """An infra failure message must never be replaced by contradiction
    disclosure — retrieval failing means we don't actually know whether
    the sources conflict."""
    state = {"retrieval_error": "Qdrant unreachable", "contradictions": ["should not appear"]}
    result = safe_fallback_node(state)
    assert "temporarily unavailable" in result["final_answer"].lower()
    assert "should not appear" not in result["final_answer"]
