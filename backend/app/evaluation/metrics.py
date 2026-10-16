"""
Evaluation metrics (spec section 20).

Each function is labeled REAL or PROXY in its docstring:
  REAL  — computed exactly from ground truth, no approximation.
  PROXY — a computable stand-in for a metric that properly needs a
          semantic judge (ideally an LLM comparing meaning, not
          strings). This project has no reliable LLM access in its own
          dev sandbox (see the README's Phase 5/7 notes — no network to
          Hugging Face or a hosted LLM API), so an LLM-as-judge harness
          couldn't be built and verified working here. The proxies
          below still give a genuine, reproducible signal — just a
          cruder one than a semantic judge would. Swapping a proxy for
          a real LLM-judge call is a contained change (one function),
          not a redesign, in an environment where a judge model is
          reachable.
"""
import statistics


def retrieval_precision(citations: list[dict], expected_document_file_name: str | None) -> float:
    """REAL. Fraction of returned citations that come from the expected
    document. If no document was expected (a "no relevant evidence
    should exist" case), precision is 1.0 when nothing was cited and
    0.0 if something was cited anyway (a false positive retrieval)."""
    if expected_document_file_name is None:
        return 1.0 if not citations else 0.0
    if not citations:
        return 0.0
    matching = sum(1 for c in citations if c.get("file_name") == expected_document_file_name)
    return matching / len(citations)


def retrieval_recall_hit(citations: list[dict], expected_document_file_name: str | None) -> bool:
    """REAL. Whether the expected document appears anywhere in the
    citations — a hit/miss form of recall@k. For a "no evidence should
    exist" case, a "hit" means correctly citing nothing."""
    if expected_document_file_name is None:
        return not citations
    return any(c.get("file_name") == expected_document_file_name for c in citations)


def citation_correctness(citations: list[dict], expected_document_file_name: str | None) -> float:
    """REAL. Spec section 20 lists this as a distinct metric from
    retrieval precision, but for this system they're computed the same
    way: citations are always exactly the retrieved, authorization-
    filtered chunk set (app/agents/response_generation.py never drops
    or invents a source), so "is what was cited correct" reduces to
    "was what was retrieved correct." Kept as its own function/report
    column for fidelity to the spec's metric list, not because the
    computation differs."""
    return retrieval_precision(citations, expected_document_file_name)


def answer_relevance_proxy(answer: str, expected_keywords: list[str]) -> float:
    """PROXY for answer relevance: fraction of expected keywords that
    appear (case-insensitive) in the generated answer. A real relevance
    judge would assess whether the answer addresses the question by
    meaning, not by which words it happens to contain."""
    if not expected_keywords:
        return 1.0 if not answer.strip() else 0.5  # no keywords to check against
    answer_lower = answer.lower()
    hits = sum(1 for kw in expected_keywords if kw.lower() in answer_lower)
    return hits / len(expected_keywords)


def hallucination_flag_proxy(citations: list[dict], answer: str, answer_was_withheld: bool = False) -> bool:
    """PROXY for hallucination: flags a likely hallucination as "the
    system produced a substantive answer with zero citations." A real
    generative model with no grounding chunks has nothing to cite from
    except its own training knowledge — exactly what this project's
    retrieval-grounded design (spec section 4) exists to prevent. Not a
    claim-level fact-check; a fully-grounded answer that happens to
    also be wrong would not be caught by this proxy.

    `answer_was_withheld` must be True when the answer came from an
    explicit "insufficient evidence" refusal (amm_rag's safe-fallback
    path) rather than an actual generation attempt — a canned refusal
    has no citations and is substantive-length text, which would
    otherwise trip this proxy even though declining to answer is the
    opposite of hallucinating. Caught by an early run of this project's
    own evaluation harness reporting a 100% "hallucination rate" for
    amm_rag on cases where it had, in fact, correctly refused to guess.
    """
    if answer_was_withheld:
        return False
    substantive = len(answer.strip()) > 20
    return substantive and not citations


def confidence_calibration(confidence_scores: list[float | None], correctness_flags: list[bool]) -> dict:
    """
    REAL, as a descriptive statistic — the correctness signal itself
    (`retrieval_recall_hit`) is exact, so comparing average confidence
    between the correct and incorrect groups is a real (if small-sample)
    calibration check: a well-calibrated system should show meaningfully
    higher average confidence when it was actually right.
    """
    paired = [(c, ok) for c, ok in zip(confidence_scores, correctness_flags) if c is not None]
    correct_scores = [c for c, ok in paired if ok]
    incorrect_scores = [c for c, ok in paired if not ok]
    return {
        "avg_confidence_when_correct": round(statistics.mean(correct_scores), 3) if correct_scores else None,
        "avg_confidence_when_incorrect": round(statistics.mean(incorrect_scores), 3) if incorrect_scores else None,
        "n_correct": len(correct_scores),
        "n_incorrect": len(incorrect_scores),
    }
