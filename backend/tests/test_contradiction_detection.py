from app.agents.contradiction_detection import detect_contradictions


def test_no_contradiction_with_single_result():
    results = [{"document_id": "a", "file_name": "a.pdf", "content": "Employees get 20 days leave."}]
    assert detect_contradictions(results) == []


def test_detects_conflicting_numeric_claims_across_documents():
    results = [
        {"document_id": "a", "file_name": "policy_2023.pdf",
         "content": "Employees are entitled to 20 days of annual leave per year.",
         "created_at": "2023-01-01T00:00:00"},
        {"document_id": "b", "file_name": "policy_2024.pdf",
         "content": "The annual leave entitlement for employees is 15 days per year.",
         "created_at": "2024-01-01T00:00:00"},
    ]
    contradictions = detect_contradictions(results)
    assert len(contradictions) == 1
    assert "policy_2023.pdf" in contradictions[0]
    assert "policy_2024.pdf" in contradictions[0]
    assert "20 day" in contradictions[0]
    assert "15 day" in contradictions[0]
    # recency note should point at the newer document
    assert "policy_2024.pdf appears more recently indexed" in contradictions[0]


def test_no_contradiction_within_the_same_document():
    results = [
        {"document_id": "a", "file_name": "policy.pdf", "content": "Employees get 20 days annual leave.",
         "created_at": None},
        {"document_id": "a", "file_name": "policy.pdf", "content": "This confirms the 20 days annual leave policy.",
         "created_at": None},
    ]
    assert detect_contradictions(results) == []


def test_no_contradiction_when_values_agree():
    results = [
        {"document_id": "a", "file_name": "a.pdf", "content": "Employees get 20 days annual leave.",
         "created_at": None},
        {"document_id": "b", "file_name": "b.pdf", "content": "The annual leave policy grants 20 days per year.",
         "created_at": None},
    ]
    assert detect_contradictions(results) == []


def test_no_false_positive_for_unrelated_numeric_claims():
    """Two different numbers that aren't about the same topic must not
    be flagged — this is the whole reason for the shared-context-word
    requirement, not just comparing any two numbers with the same unit."""
    results = [
        {"document_id": "a", "file_name": "a.pdf", "content": "The office has 20 parking spaces available.",
         "created_at": None},
        {"document_id": "b", "file_name": "b.pdf", "content": "The cafeteria menu rotates every 15 days.",
         "created_at": None},
    ]
    assert detect_contradictions(results) == []


def test_no_false_positive_for_generic_word_overlap_across_different_topics():
    """
    Regression test for a real bug found by running the evaluation
    harness (data/evaluation/): "employees get 20 days of annual leave"
    and "employees may work remotely up to 3 days per week" were being
    flagged as contradicting each other, purely because both mention
    "employees" and "days" — generic words that say nothing about
    whether the two claims are on the same topic. Annual leave and
    remote-work frequency are unrelated facts and must never be
    compared as if they were the same claim.
    """
    results = [
        {"document_id": "a", "file_name": "leave_policy.pdf",
         "content": "Employees are entitled to 20 days of annual leave per year.", "created_at": None},
        {"document_id": "b", "file_name": "remote_work_policy.pdf",
         "content": "Employees may work remotely up to 3 days per week.", "created_at": None},
    ]
    assert detect_contradictions(results) == []


def test_no_contradiction_for_different_units():
    results = [
        {"document_id": "a", "file_name": "a.pdf", "content": "The onboarding process takes 20 days.",
         "created_at": None},
        {"document_id": "b", "file_name": "b.pdf", "content": "The onboarding budget is 20 dollars per employee.",
         "created_at": None},
    ]
    assert detect_contradictions(results) == []


def test_deduplicates_identical_contradiction_pairs():
    """The same conflicting claim shouldn't be reported twice even if it
    appears in multiple overlapping context windows."""
    results = [
        {"document_id": "a", "file_name": "a.pdf",
         "content": "Employees get 20 days annual leave. Annual leave is 20 days total.",
         "created_at": None},
        {"document_id": "b", "file_name": "b.pdf",
         "content": "Employees get 15 days annual leave. Annual leave is 15 days total.",
         "created_at": None},
    ]
    contradictions = detect_contradictions(results)
    # some duplicates are expected across multiple claim pairs, but the
    # exact same (doc, value, doc, value, context) pairing must not repeat
    assert len(contradictions) == len(set(contradictions))


def test_handles_missing_created_at_gracefully():
    results = [
        {"document_id": "a", "file_name": "a.pdf", "content": "Employees get 20 days annual leave.",
         "created_at": None},
        {"document_id": "b", "file_name": "b.pdf", "content": "Annual leave is 15 days for employees.",
         "created_at": None},
    ]
    contradictions = detect_contradictions(results)
    assert len(contradictions) == 1
    assert "more recently indexed" not in contradictions[0]
