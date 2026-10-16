from app.evaluation import metrics


def test_retrieval_precision_all_correct():
    citations = [{"file_name": "a.pdf"}, {"file_name": "a.pdf"}]
    assert metrics.retrieval_precision(citations, "a.pdf") == 1.0


def test_retrieval_precision_partial():
    citations = [{"file_name": "a.pdf"}, {"file_name": "b.pdf"}]
    assert metrics.retrieval_precision(citations, "a.pdf") == 0.5


def test_retrieval_precision_no_citations():
    assert metrics.retrieval_precision([], "a.pdf") == 0.0


def test_retrieval_precision_no_evidence_case_correct_when_empty():
    assert metrics.retrieval_precision([], None) == 1.0


def test_retrieval_precision_no_evidence_case_penalized_on_false_positive():
    assert metrics.retrieval_precision([{"file_name": "a.pdf"}], None) == 0.0


def test_retrieval_recall_hit_true_when_expected_doc_present():
    citations = [{"file_name": "b.pdf"}, {"file_name": "a.pdf"}]
    assert metrics.retrieval_recall_hit(citations, "a.pdf") is True


def test_retrieval_recall_hit_false_when_expected_doc_missing():
    citations = [{"file_name": "b.pdf"}]
    assert metrics.retrieval_recall_hit(citations, "a.pdf") is False


def test_retrieval_recall_hit_true_for_correctly_empty_no_evidence_case():
    assert metrics.retrieval_recall_hit([], None) is True


def test_citation_correctness_matches_precision():
    citations = [{"file_name": "a.pdf"}, {"file_name": "b.pdf"}]
    assert metrics.citation_correctness(citations, "a.pdf") == metrics.retrieval_precision(citations, "a.pdf")


def test_answer_relevance_proxy_all_keywords_present():
    assert metrics.answer_relevance_proxy("Employees get 20 days of leave.", ["20", "days", "leave"]) == 1.0


def test_answer_relevance_proxy_partial_keywords():
    assert metrics.answer_relevance_proxy("Employees get some leave.", ["20", "days", "leave"]) == 1 / 3


def test_answer_relevance_proxy_case_insensitive():
    assert metrics.answer_relevance_proxy("EMPLOYEES GET 20 DAYS OF LEAVE.", ["20", "days"]) == 1.0


def test_hallucination_flag_true_for_substantive_answer_with_no_citations():
    answer = "Based on general knowledge, the policy likely allows for flexible leave arrangements."
    assert metrics.hallucination_flag_proxy([], answer) is True


def test_hallucination_flag_false_when_citations_present():
    answer = "Based on general knowledge, the policy likely allows for flexible leave arrangements."
    assert metrics.hallucination_flag_proxy([{"file_name": "a.pdf"}], answer) is False


def test_hallucination_flag_false_for_short_non_substantive_answer():
    assert metrics.hallucination_flag_proxy([], "No.") is False


def test_hallucination_flag_false_for_withheld_answer_despite_no_citations():
    """
    Regression test for a real bug found by running the evaluation
    harness: a safe-fallback "insufficient evidence" refusal has no
    citations and is substantive-length text, which would otherwise trip
    this proxy — even though declining to answer is the opposite of
    hallucinating.
    """
    refusal = "Insufficient evidence was found in the organization's knowledge base to answer this confidently."
    assert metrics.hallucination_flag_proxy([], refusal, answer_was_withheld=True) is False


def test_hallucination_flag_still_true_for_unwithheld_answer_with_no_citations():
    answer = "Based on general knowledge, the policy likely allows for flexible leave arrangements."
    assert metrics.hallucination_flag_proxy([], answer, answer_was_withheld=False) is True


def test_confidence_calibration_higher_confidence_when_correct():
    result = metrics.confidence_calibration(
        confidence_scores=[0.9, 0.85, 0.2, 0.3],
        correctness_flags=[True, True, False, False],
    )
    assert result["avg_confidence_when_correct"] > result["avg_confidence_when_incorrect"]
    assert result["n_correct"] == 2
    assert result["n_incorrect"] == 2


def test_confidence_calibration_handles_missing_scores():
    result = metrics.confidence_calibration(
        confidence_scores=[None, 0.9],
        correctness_flags=[True, True],
    )
    assert result["n_correct"] == 1
    assert result["avg_confidence_when_incorrect"] is None
