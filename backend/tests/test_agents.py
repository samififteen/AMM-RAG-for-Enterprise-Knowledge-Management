from app.agents.modality_selection import modality_selection_node
from app.agents.query_understanding import query_understanding_node
from app.agents.verification import compute_confidence, evidence_verification_node


def test_query_understanding_detects_policy_intent():
    result = query_understanding_node({"query": "What is our annual leave policy?"})
    assert result["intent"] == "policy_lookup"
    assert result["required_modalities"] == ["text"]
    assert result["requires_multi_modal"] is False


def test_query_understanding_detects_financial_modality():
    result = query_understanding_node({"query": "Show me the quarterly revenue spreadsheet"})
    assert "spreadsheet" in result["required_modalities"]
    assert result["intent"] == "financial_analysis"


def test_query_understanding_detects_multiple_modalities():
    result = query_understanding_node({"query": "Show me the sales trend chart and slide deck"})
    assert result["requires_multi_modal"] is True
    assert len(result["required_modalities"]) > 1


def test_query_understanding_defaults_to_text_and_general_question():
    result = query_understanding_node({"query": "hello there"})
    assert result["required_modalities"] == ["text"]
    assert result["intent"] == "general_question"


def test_query_understanding_always_appends_a_trace_entry():
    result = query_understanding_node({"query": "anything"})
    assert len(result["agent_trace"]) == 1
    assert result["agent_trace"][0]["agent"] == "query_understanding"


def test_modality_selection_skips_filter_for_generic_text_queries():
    state = {"required_modalities": ["text"]}
    result = modality_selection_node(state)
    assert result["retrieval_plan"]["modality_filter"] is None
    assert result["retrieval_plan"]["strategy"] == "dense_vector"


def test_modality_selection_builds_filter_for_specific_modalities():
    state = {"required_modalities": ["spreadsheet"]}
    result = modality_selection_node(state)
    plan = result["retrieval_plan"]
    assert plan["modality_filter"] is not None
    assert "spreadsheet" in plan["modality_filter"]
    assert "table" in plan["modality_filter"]  # spreadsheet queries should also catch table content
    assert plan["strategy"] == "dense_vector_modality_filtered"


def test_confidence_formula_no_results_is_zero():
    confidence, breakdown = compute_confidence([], top_k=5)
    assert confidence == 0.0
    assert breakdown["retrieval_score"] == 0.0


def test_confidence_formula_rewards_strong_agreeing_multi_source_evidence():
    strong_results = [
        {"score": 0.9, "document_id": "doc-a"},
        {"score": 0.88, "document_id": "doc-b"},
        {"score": 0.91, "document_id": "doc-c"},
    ]
    confidence, breakdown = compute_confidence(strong_results, top_k=3)
    assert confidence > 0.8
    assert breakdown["source_quality"] == 1.0  # all 3 from distinct documents


def test_confidence_formula_penalizes_weak_single_source_evidence():
    weak_results = [{"score": 0.2, "document_id": "doc-a"}]
    confidence, _ = compute_confidence(weak_results, top_k=5)
    assert confidence < 0.5


def test_confidence_formula_coverage_is_not_penalized_by_a_large_top_k():
    """
    Regression test for a real bug found while building this: dividing
    coverage by the raw requested top_k made a retry (which doubles
    top_k) look like *worse* coverage than the original attempt, even
    with the same good results. Coverage should saturate at a small
    fixed number of corroborating sources instead.
    """
    results = [
        {"score": 0.9, "document_id": "doc-a"},
        {"score": 0.9, "document_id": "doc-b"},
        {"score": 0.9, "document_id": "doc-c"},
    ]
    _, small_top_k_breakdown = compute_confidence(results, top_k=3)
    _, large_top_k_breakdown = compute_confidence(results, top_k=10)
    assert small_top_k_breakdown["answer_coverage"] == large_top_k_breakdown["answer_coverage"] == 1.0


def test_confidence_formula_agreement_penalizes_score_dispersion():
    tight_scores = [{"score": 0.8, "document_id": f"doc-{i}"} for i in range(3)]
    scattered_scores = [{"score": s, "document_id": f"doc-{i}"} for i, s in enumerate([0.9, 0.3, 0.1])]

    tight_confidence, tight_breakdown = compute_confidence(tight_scores, top_k=3)
    scattered_confidence, scattered_breakdown = compute_confidence(scattered_scores, top_k=3)

    assert tight_breakdown["evidence_agreement"] > scattered_breakdown["evidence_agreement"]


def test_confidence_formula_applies_contradiction_penalty():
    results = [
        {"score": 0.9, "document_id": "doc-a"},
        {"score": 0.9, "document_id": "doc-b"},
    ]
    without_contradictions, breakdown_clean = compute_confidence(results, top_k=3, contradictions=[])
    with_contradictions, breakdown_penalized = compute_confidence(
        results, top_k=3, contradictions=["doc-a says 20 days, doc-b says 15 days"]
    )
    assert with_contradictions < without_contradictions
    assert breakdown_penalized["contradiction_penalty"] == 0.15
    assert breakdown_clean["contradiction_penalty"] == 0.0


def test_confidence_formula_caps_contradiction_penalty():
    results = [{"score": 0.9, "document_id": "doc-a"}, {"score": 0.9, "document_id": "doc-b"}]
    many_contradictions = [f"conflict {i}" for i in range(10)]
    _, breakdown = compute_confidence(results, top_k=3, contradictions=many_contradictions)
    assert breakdown["contradiction_penalty"] == 0.5  # capped, not 1.5


def test_evidence_verification_node_detects_and_reports_contradictions():
    state = {
        "top_k": 5,
        "retrieved_results": [
            {"score": 0.9, "document_id": "doc-a", "file_name": "policy_2023.pdf",
             "content": "Employees are entitled to 20 days of annual leave per year.",
             "created_at": "2023-01-01T00:00:00"},
            {"score": 0.9, "document_id": "doc-b", "file_name": "policy_2024.pdf",
             "content": "The annual leave entitlement for employees is 15 days per year.",
             "created_at": "2024-01-01T00:00:00"},
        ],
    }
    result = evidence_verification_node(state)
    assert len(result["contradictions"]) == 1
    assert "policy_2023.pdf" in result["contradictions"][0]
    assert "contradiction" in result["verification_reason"].lower()
    assert "contradiction" in result["agent_trace"][0]["summary"].lower()


def test_evidence_verification_node_no_contradictions_for_agreeing_sources():
    state = {
        "top_k": 5,
        "retrieved_results": [
            {"score": 0.9, "document_id": "doc-a", "file_name": "a.pdf",
             "content": "Employees get 20 days annual leave.", "created_at": None},
            {"score": 0.9, "document_id": "doc-b", "file_name": "b.pdf",
             "content": "The policy grants 20 days annual leave.", "created_at": None},
        ],
    }
    result = evidence_verification_node(state)
    assert result["contradictions"] == []
