"""
Contradiction detection (spec section 9).

Deliberately a deterministic, numeric-claim comparison rather than an
LLM call — same philosophy as Query Understanding
(app/agents/query_understanding.py): a real, well-defined technique
(extract "N <unit>" claims, compare claims that share enough
*topically distinctive* surrounding context across DIFFERENT
documents), not a workaround for this sandbox's unreliable LLM access.
It catches exactly the spec's own example (two documents stating a
different number of leave days) and similar numeric-fact conflicts. It
does not catch prose-level contradictions with no shared number
("remote work is discouraged" vs. "remote work is encouraged") — that
would need real semantic comparison, a natural place for an LLM-based
enhancement later.

Generic enterprise-document words ("employees", "policy", "year", the
unit word itself) are deliberately excluded from the context-overlap
signal — found via live testing that without this, two *unrelated*
numeric claims (20 days of annual leave vs. 3 days of remote work per
week) would trivially share words like "days" and "employees" and be
flagged as a false contradiction. Requiring more topically distinctive
overlap is what separates "these two claims are about the same fact"
from "these two sentences are both about company policy."

Spec section 9 also asks the system to examine "document date, version,
source authority, metadata, approval status" when trying to resolve a
conflict. Only recency (a chunk's indexing time, the closest proxy this
schema has) is available here — used as a best-effort note, never as a
silent resolution: every contradiction is still surfaced to the user
regardless of whether a "more recent" source was identified, matching
spec's "never silently select one source without justification."
"""
import re
from itertools import combinations

_NUMBER_UNIT_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(days?|dollars?|hours?|percent|years?|months?|weeks?|times?)",
    re.IGNORECASE,
)
_STOPWORDS = {
    "this", "that", "with", "from", "have", "will", "your", "their",
    "there", "these", "those", "than", "then", "also", "such", "each",
    "will", "were", "been",
}
# Words too generic across a typical enterprise document corpus to signal
# that two claims are actually about the *same* topic — without this,
# two completely unrelated "N days" claims (leave days vs. remote-work
# days per week) would trivially share words like "days" and "employees"
# and be flagged as a false contradiction. Unit words (day, dollar, hour,
# ...) are covered separately below since they vary by claim.
_GENERIC_ENTERPRISE_WORDS = {
    "employee", "employees", "staff", "company", "policy", "policies",
    "year", "years", "must", "should", "required", "requires", "require",
    "shall", "will", "may", "per",
}
_UNIT_WORDS = {"day", "dollar", "hour", "percent", "year", "month", "week", "time"}
_MIN_SHARED_CONTEXT_WORDS = 2


def _significant_words(text: str) -> frozenset[str]:
    words = re.findall(r"[a-z]+", text.lower())
    return frozenset(
        w for w in words
        if len(w) > 3
        and w not in _STOPWORDS
        and w not in _GENERIC_ENTERPRISE_WORDS
        and w.rstrip("s") not in _UNIT_WORDS
    )


def _extract_claims(content: str) -> list[tuple[frozenset, float, str]]:
    """Each claim is (surrounding-context keywords, number, unit)."""
    claims = []
    for match in _NUMBER_UNIT_RE.finditer(content):
        number = float(match.group(1))
        unit = match.group(2).lower().rstrip("s")
        start = max(0, match.start() - 50)
        end = min(len(content), match.end() + 20)
        # Extend to word boundaries — a raw character slice can truncate
        # a word at either edge (e.g. cut "annual" down to "annua"),
        # which would make two windows over the same underlying word look
        # like different context, breaking both matching and dedup.
        while start > 0 and content[start - 1].isalpha():
            start -= 1
        while end < len(content) and content[end].isalpha():
            end += 1
        context = _significant_words(content[start:end])
        claims.append((context, number, unit))
    return claims


def _more_recent_file(r1: dict, r2: dict) -> str | None:
    c1, c2 = r1.get("created_at"), r2.get("created_at")
    if not c1 or not c2 or c1 == c2:
        return None
    return r1["file_name"] if c1 > c2 else r2["file_name"]


def detect_contradictions(results: list[dict]) -> list[str]:
    """
    `results` are the serialized retrieval results (see
    app/agents/retrieval.py) — each needs `document_id`, `file_name`,
    `content`, and ideally `created_at` (for the recency note). Returns
    human-readable contradiction descriptions, or an empty list.
    """
    claims_by_result = [(r, _extract_claims(r.get("content", ""))) for r in results]
    contradictions: list[str] = []
    seen_pairs: set[tuple] = set()

    for (r1, claims1), (r2, claims2) in combinations(claims_by_result, 2):
        if r1["document_id"] == r2["document_id"]:
            continue  # only cross-document conflicts count as contradictions

        for ctx1, num1, unit1 in claims1:
            for ctx2, num2, unit2 in claims2:
                if unit1 != unit2 or num1 == num2:
                    continue
                shared = ctx1 & ctx2
                if len(shared) < _MIN_SHARED_CONTEXT_WORDS:
                    continue

                pair_key = (
                    frozenset([r1["document_id"], r2["document_id"]]),
                    unit1,
                    frozenset([num1, num2]),
                )
                if pair_key in seen_pairs:
                    continue
                seen_pairs.add(pair_key)

                topic = ", ".join(sorted(shared)[:3])
                more_recent = _more_recent_file(r1, r2)
                note = f" ({more_recent} appears more recently indexed)" if more_recent else ""
                contradictions.append(
                    f"Regarding {topic}: {r1['file_name']} states {num1:g} {unit1}(s) while "
                    f"{r2['file_name']} states {num2:g} {unit1}(s){note}."
                )

    return contradictions
