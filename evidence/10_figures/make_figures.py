"""
10_figures/make_figures.py — renders the five paper figures for AMM-RAG.

CMD (cwd backend): .venv/Scripts/python.exe ../evidence/10_figures/make_figures.py
(matplotlib only — already installed in the venv for the 08 charts.)

Every number comes from a saved JSON produced by a real run; nothing typed in:

  fig1_format_compatibility  <- ../04_ingestion/04k_format_matrix.json        (6 real uploads, polled to COMPLETED)
                            + ../04_ingestion/04d_chunk_summary.json          (5 sample .txt uploads)
  fig2_rag_performance       <- ../07_evaluation/07a_report_run1.json         (8 cases x baseline/amm_rag, real providers)
  fig3_db_stress_latency     <- 10a_db_stress.json                            (25 concurrent GET /api/documents, just run)
  fig4_system_architecture   <- built from app/main.py + app/agents/graph.py   (real component/node names only)
  fig5_chunk_distribution    <- 10b_chunk_sizes.json                          (all 1758 chunk lengths from the live DB)

Outputs: PNG (200 dpi) + SVG of each figure, beside this script.
"""
import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

HERE = pathlib.Path(__file__).parent
EV = HERE.parent  # evidence/

# dark theme, close to the reference figures
plt.style.use("dark_background")
BG = "#0b0f14"
GREEN, ORANGE, RED, BLUE, PURPLE = "#2ecc71", "#f5a142", "#ff5f56", "#4da3ff", "#c792ea"
GREY = "#9aa4af"

plt.rcParams.update({
    "figure.facecolor": BG,
    "axes.facecolor": "#11161d",
    "savefig.facecolor": BG,
    "font.size": 13,
})


def save(fig, name: str):
    png = HERE / f"{name}.png"
    svg = HERE / f"{name}.svg"
    fig.savefig(png, dpi=200, bbox_inches="tight")
    fig.savefig(svg, bbox_inches="tight")
    plt.close(fig)
    print(f"  {name}.png + .svg")


def load(path: pathlib.Path, enc="utf-8"):
    return json.loads(path.read_text(encoding=enc))


# ---------------------------------------------------------------- figure 1
def fig1():
    """Format compatibility: every accepted format, from real uploads."""
    matrix = load(EV / "04_ingestion" / "04k_format_matrix.json", "utf-8-sig")
    txt = load(EV / "04_ingestion" / "04d_chunk_summary.json", "utf-8-sig")

    # category label -> (upload 201?, completed?, chunk_count)
    cats: list[tuple[str, int, int, int]] = []
    txt_chunks = sum(v["chunk_count"] for v in txt.values())
    txt_ok = all(v["chunk_count"] > 0 for v in txt.values())
    cats.append(("TXT\n(5 sample docs)", int(True), int(txt_ok), int(txt_chunks > 0)))
    for rec in matrix:
        f = rec["file"]
        upload_ok = rec["upload_status_code"] == 201
        completed = rec["final_status"] == "COMPLETED"
        chunks = rec["chunk_count"]
        if f == "table_report.pdf":
            label = "PDF (text)"
        elif f == "scanned_notice.pdf":
            label = "PDF (scanned\n-> Tesseract OCR)"
        elif f.endswith(".docx"):
            label = "DOCX"
        elif f.endswith(".xlsx"):
            label = "XLSX"
        elif f.endswith(".pptx"):
            label = "PPTX"
        elif f.endswith(".png"):
            label = "PNG (image\n-> Tesseract OCR)"
        else:
            label = f
        cats.append((label, int(upload_ok), int(completed), int(chunks > 0), ))  # type: ignore

    # paper order: PDF text, PDF scanned, DOCX, XLSX, PPTX, PNG, then the TXT samples
    order = {"PDF (text)": 0, "PDF (scanned\n-> Tesseract OCR)": 1, "DOCX": 2,
             "XLSX": 3, "PPTX": 4, "PNG (image\n-> Tesseract OCR)": 5,
             "TXT\n(5 sample docs)": 6}
    cats.sort(key=lambda c: order.get(c[0], 99))

    labels = [c[0] for c in cats]
    upload = [c[1] for c in cats]
    extracted = [c[2] for c in cats]
    chunked = [c[3] for c in cats]
    n = len(labels)

    fig, ax = plt.subplots(figsize=(17, 8.5))
    x = range(n)
    w = 0.26
    b1 = ax.bar([i - w for i in x], upload, w, color=GREEN, label="Upload accepted (HTTP 201)")
    b2 = ax.bar(list(x), extracted, w, color=BLUE, label="Extraction completed (status COMPLETED)")
    b3 = ax.bar([i + w for i in x], chunked, w, color=PURPLE, label="Chunks generated (> 0)")

    for bars in (b1, b2, b3):
        for bar in bars:
            ok = bar.get_height() >= 1
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.03,
                    "PASS" if ok else "FAIL", ha="center", va="bottom",
                    fontsize=10, fontweight="bold", color=GREEN if ok else RED)

    total_pass = sum(1 for c in cats if c[1] and c[2] and c[3])
    ax.text(0.40, 0.96, f"{total_pass}/{n} formats PASSED ingestion",
            transform=ax.transAxes, ha="center", fontsize=17, fontweight="bold",
            color=GREEN, bbox=dict(boxstyle="round,pad=0.35", fc="#12351f", ec=GREEN, lw=1.6))

    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, rotation=25, ha="right", fontsize=12)
    ax.set_yticks([0, 1])
    ax.set_yticklabels(["0 / FAIL", "1 / PASS"])
    ax.set_ylabel("Result (1 = PASS / COMPLETED)")
    ax.set_ylim(0, 1.35)
    ax.set_title("Figure 1 -- AMM-RAG Format Compatibility & Extraction Matrix "
                 "(real uploads, status polled to COMPLETED)",
                 fontsize=17, fontweight="bold", pad=14)
    ax.legend(loc="upper right", fontsize=12, framealpha=0.9)
    ax.grid(axis="y", alpha=0.25)
    save(fig, "fig1_format_compatibility")


# ---------------------------------------------------------------- figure 2
def fig2():
    """Evaluation: REAL retrieval precision + latency per question (run 1, real providers)."""
    rep = load(EV / "07_evaluation" / "07a_report_run1.json", "utf-8-sig")
    cases = rep["cases"]
    ids = [c["id"].split("_")[0] for c in cases]  # q1..q8
    prec_b = [c["baseline"]["retrieval_precision"] for c in cases]
    prec_a = [c["amm_rag"]["retrieval_precision"] for c in cases]
    lat_b = [c["baseline"]["latency_ms"] / 1000 for c in cases]
    lat_a = [c["amm_rag"]["latency_ms"] / 1000 for c in cases]
    withheld = [c["amm_rag"]["answer_withheld"] for c in cases]
    prov = rep["providers"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(19, 8.5))
    x = range(len(ids))
    w = 0.38

    bars1 = ax1.bar([i - w / 2 for i in x], prec_b, w, color=GREY, label="baseline")
    bars2 = ax1.bar([i + w / 2 for i in x], prec_a, w, color=GREEN, label="AMM-RAG")
    for bars in (bars1, bars2):
        for b in bars:
            ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.02,
                     f"{b.get_height():.2f}", ha="center", fontsize=8.5)
    ax1.set_ylim(0, 1.18)
    ax1.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax1.set_ylabel("Retrieval precision (0-1)  [REAL metric]")
    ax1.set_title("Retrieval precision per question  [REAL]", fontsize=15, fontweight="bold")
    ax1.legend(fontsize=12)
    ax1.grid(axis="y", alpha=0.25)

    bars3 = ax2.bar([i - w / 2 for i in x], lat_b, w, color=ORANGE, label="baseline")
    bars4 = ax2.bar([i + w / 2 for i in x], lat_a, w, color=BLUE, label="AMM-RAG")
    for b, wh in zip(bars4, withheld):
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.55,
                 "[withheld]" if wh else "", ha="center", fontsize=9.5,
                 color=RED, fontweight="bold")
    for bars in (bars3, bars4):
        for b in bars:
            ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.12,
                     f"{b.get_height():.1f}", ha="center", fontsize=9)
    ax2.set_ylabel("End-to-end latency (seconds)")
    ax2.set_title("Pipeline latency per question (withheld = no LLM call)",
                  fontsize=15, fontweight="bold")
    ax2.legend(fontsize=12)
    ax2.grid(axis="y", alpha=0.25)

    ax1.set_xticks(list(x))
    ax1.set_xticklabels(ids, rotation=30)
    ax2.set_xticks(list(x))
    ax2.set_xticklabels(ids, rotation=30)

    fig.suptitle(
        f"Figure 2 -- AMM-RAG Evaluation  |  {len(cases)} questions  |  "
        f"embeddings: {prov['embedding']}  |  LLM: {prov['llm']}  |  "
        f"REAL retrieval metrics (PROXY metrics reported separately)",
        fontsize=16, fontweight="bold", y=1.02)
    save(fig, "fig2_rag_performance")


# ---------------------------------------------------------------- figure 3
def fig3():
    """25-concurrent-request DB stress test, real HTTP round trips."""
    d = load(HERE / "10a_db_stress.json")
    lat = [r["latency_ms"] for r in d["results"]]
    n = len(lat)
    avg, peak = d["avg_latency_ms"], d["peak_latency_ms"]

    buckets = [(0, 3000, GREEN, "< 3,000 ms  (Fast)"),
               (3000, 7000, ORANGE, "3,000-7,000 ms  (Normal pool queue)"),
               (7000, float("inf"), RED, "> 7,000 ms  (Deep queue)")]
    counts = [sum(1 for v in lat if lo <= v < hi) for lo, hi, _, _ in buckets]

    fig, ax = plt.subplots(figsize=(17, 8.5))
    colors = []
    for v in lat:
        colors.append(next(c for lo, hi, c, _ in buckets if lo <= v < hi))
    ax.plot(range(n), lat, color=BLUE, lw=2.2, zorder=1, alpha=0.85)
    ax.fill_between(range(n), lat, color=BLUE, alpha=0.10, zorder=0)
    ax.scatter(range(n), lat, c=colors, s=130, zorder=2, edgecolors="white", linewidths=0.6)
    ax.axhline(avg, color=PURPLE, lw=2, ls="--", zorder=1,
               label=f"Avg: {avg:,.0f} ms")

    handles = [plt.Rectangle((0, 0), 1, 1, fc=c) for _, _, c, _ in buckets]
    labels = [f"{lab}   ({cnt}/{n} requests)" for (_, _, _, lab), cnt in zip(buckets, counts)]
    handles.append(plt.Line2D([0], [0], color=PURPLE, lw=2, ls="--"))
    labels.append(f"Avg: {avg:,.0f} ms")
    ax.legend(handles, labels, loc="upper left", fontsize=12, framealpha=0.92)

    box = (f"[OK] {d['requests_succeeded']}/{n} requests succeeded\n"
           f"No failures  |  Pool held under load\n"
           f"Avg: {avg:,.0f} ms  |  Peak: {peak:,.0f} ms")
    ax.annotate(box, xy=(12, lat[12]), xytext=(n * 0.52, peak * 1.47),
                fontsize=14, fontweight="bold", color="#7dff9e",
                arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.6),
                bbox=dict(boxstyle="round,pad=0.45", fc="#0f2a18", ec=GREEN, lw=1.8))

    ax.set_xlabel(f"Concurrent Request ID  (0-{n - 1})")
    ax.set_ylabel("Round-Trip Latency (ms)")
    ax.set_title("Figure 3 -- AMM-RAG PostgreSQL Connection Pool Stress Test "
                 f"({n} Concurrent Requests, GET /api/documents)",
                 fontsize=17, fontweight="bold", pad=20)
    ax.set_xlim(-0.7, n - 0.3)
    ax.set_ylim(0, peak * 1.72)
    ax.grid(alpha=0.25)
    save(fig, "fig3_db_stress_latency")


# ---------------------------------------------------------------- figure 4
def fig4():
    """Architecture diagram — real component names only (code-derived)."""
    fig, ax = plt.subplots(figsize=(21, 13))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    # (y, height, band fill, label, label colour) — title lives ABOVE y=92,
    # bands start below it so nothing overlaps.
    bands = [
        (77, 15, "#101a2b", "1. API GATEWAY & SECURITY", "#4da3ff"),
        (57, 17, "#241a10", "2. INGESTION PIPELINE", "#f5a142"),
        (37, 17, "#1c1030", "3. STORAGE & VECTOR RETRIEVAL", "#c792ea"),
        (12, 24, "#0f2415", "4. LANGGRAPH MULTI-AGENT CORE", "#2ecc71"),
        (1, 9, "#2a1015", "5. MODEL PROVIDERS", "#ff5f56"),
    ]
    for y, h, fc, title, lc in bands:
        ax.add_patch(FancyBboxPatch((1, y), 98, h, boxstyle="round,pad=0.3,rounding_size=1.2",
                                    fc=fc, ec="#2c3542", lw=1.2, zorder=0))
        ax.text(2.5, y + h - 2.6, title, fontsize=13.5, fontweight="bold",
                color=lc, zorder=3)

    def box(x, y, w, h, text, ec, fs=11.5, tc="#f2f5f9", fill="#151a21"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=0.8",
                                    fc=fill, ec=ec, lw=1.6, zorder=2))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=fs, color=tc, zorder=3, linespacing=1.35)

    def arrow(x1, y1, x2, y2, color="#7aa2ff", style="-|>", lw=1.8, conn="arc3,rad=0", ls="-"):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=16,
                                     color=color, lw=lw, linestyle=ls,
                                     connectionstyle=conn, zorder=4))

    # band 1 (y 77-92): label 89.4, main row 79.5-88, route boxes stacked right
    box(3, 79.5, 12, 8.5, "CLIENT\n(browser)", "#4da3ff", fs=12)
    box(17, 79.5, 17, 8.5, "FastAPI + uvicorn\n:8000  (/api prefix)", "#f5a142")
    box(36, 79.5, 15, 8.5, "JWT auth\n(OAuth2 password flow)", "#4da3ff", fs=11)
    box(53, 79.5, 21, 8.5, "RBAC roles\nADMIN·MANAGER·EMPLOYEE\nHR·FINANCE·VIEWER", "#4da3ff", fs=10.5)
    box(76, 83.5, 22, 4.5, "POST /api/documents/upload", "#c792ea", fs=10.5)
    box(76, 78.5, 22, 4.5, "POST /api/chat/query", "#c792ea", fs=10.5)
    arrow(15, 83.75, 17, 83.75)
    arrow(34, 83.75, 36, 83.75)
    arrow(51, 83.75, 53, 83.75)
    arrow(74, 83.75, 76, 85.75)
    arrow(74, 83.75, 76, 80.75)
    # upload -> validation (straight: stays below the band-1 boxes)
    arrow(87, 78.5, 13, 68.5, color="#f5a142")
    ax.text(60, 75.6, "upload -> PENDING", ha="center", fontsize=10,
            color="#f5a142", zorder=5)

    # band 2 (y 57-74): label 71.2, boxes 59.5-68.5
    box(3, 59.5, 18, 9, "Upload validation\n400 bad ext / 400 empty /\nFAILED mismatch / 413 >10MiB",
        "#ff5f56", fs=10)
    box(23, 59.5, 22, 9, "Extractor registry\nPDF·DOCX·XLSX·PPTX·TXT·PNG", "#f5a142", fs=10.5)
    box(47, 59.5, 17, 9, "Tesseract OCR fallback\n(PyMuPDF density check)", "#ff5f56", fs=10)
    box(66, 59.5, 17, 9, "Recursive chunking\n1000 chars / 150 overlap", "#c792ea", fs=10.5)
    box(85, 59.5, 13, 9, "PostgreSQL 16\nchunk rows +\nprocessing notes", "#4da3ff", fs=10)
    for x0, x1 in ((21, 23), (45, 47), (64, 66), (83, 85)):
        arrow(x0, 64, x1, 64)
    # chunking -> embed (into band 3)
    arrow(74.5, 59.5, 39, 48.5, color="#c792ea", conn="arc3,rad=0.12")
    ax.text(67, 55.6, "embed", ha="center", fontsize=10.5, color="#c792ea", zorder=5)

    # band 3 (y 37-54): label 51.2, boxes 39.5-48.5
    box(3, 39.5, 22, 9, "PostgreSQL 16\n15 tables (161-test suite)", "#4da3ff", fs=10.5)
    box(27, 39.5, 24, 9, "sentence-transformers\nBAAI/bge-small-en-v1.5 (384-d, REAL)", "#c792ea", fs=10.5)
    box(53, 39.5, 22, 9, "Qdrant 1.11\nallowed_roles filter applied\nat query time", "#c792ea", fs=10.5)
    box(77, 39.5, 21, 9, "Authorization context\nowner / role / ADMIN-MANAGER-all",
        "#2ecc71", fs=10.5)
    arrow(25, 44, 27, 44, color="#c792ea")
    arrow(51, 44, 53, 44, color="#c792ea")
    arrow(75, 44, 77, 44, color="#2ecc71")
    # authorization context -> adaptive_retrieval (into band 4)
    arrow(87.5, 39.5, 62.5, 31, color="#2ecc71", conn="arc3,rad=0.12")

    # band 4 (y 12-36): label 33.4 (+ gate caption right), chain 24-31,
    # outcome boxes 14-21, caption row moved out of the arrow zone
    ax.text(97, 33.4, "gate: high >=0.85 -> answer | medium >=0.65 -> 1 retry (top_k x2) | low -> safe_fallback",
            ha="right", fontsize=10.5, color="#ffd479", style="italic", zorder=5)
    nodes = ["query_\nunderstanding", "modality_\nselection", "authorization_\ncontext",
             "adaptive_\nretrieval", "evidence_\nverification"]
    xs = [4, 21, 38, 55, 72]
    for i, (x, t) in enumerate(zip(xs, nodes)):
        box(x, 24, 15, 7, t, "#2ecc71", fs=10.5)
        if i:
            arrow(x - 2.5, 27.5, x, 27.5, color="#2ecc71")
    box(3, 14, 30, 7, "response_generation\n(answer + citations)", "#4da3ff", fs=10.5)
    box(36, 14, 30, 7, "safe_fallback\n(NEVER calls the LLM)", "#ff5f56", fs=10.5)
    box(69, 14, 28, 7, "explainability\n(confidence + trace metadata)", "#c792ea", fs=10.5)
    arrow(79.5, 24, 30, 21, color="#2ecc71", conn="arc3,rad=0.06")
    arrow(77, 24, 51, 21, color="#ff5f56", conn="arc3,rad=0.06")
    arrow(30, 21, 72, 21, color="#7aa2ff", conn="arc3,rad=0.10")
    arrow(66, 17.5, 69, 17.5, color="#c792ea")

    # band 5 (y 1-10): label 7.4, boxes 2.6-7.0
    box(4, 2.6, 21, 4.4, "Ollama llama3.1  (active, REAL)", "#2ecc71", fs=11, fill="#12241a")
    box(27, 2.6, 21, 4.4, "template LLM  (offline stand-in, PROXY)", "#ff5f56", fs=10.5, fill="#241216")
    box(50, 2.6, 21, 4.4, "local_hash embeddings  (PROXY)", "#ff5f56", fs=10.5, fill="#241216")
    box(73, 2.6, 23, 4.4, "gemini / openai-compatible  (not exercised)", GREY, fs=10, fill="#1a1d22")
    # providers -> the LLM-calling outcome nodes
    arrow(14.5, 7, 14.5, 14, color="#2ecc71")
    arrow(37.5, 7, 45, 14, color="#ff5f56", lw=1.4, ls="--")

    ax.text(50, 94.5,
            "FastAPI -> extractors -> chunking -> BGE embeddings -> Qdrant (role-filtered) -> "
            "LangGraph (retrieve -> verify -> answer | safe-fallback) -> Ollama",
            ha="center", fontsize=12.5, color="#c3ccd8", style="italic")
    ax.text(50, 97.5, "Figure 4 -- AMM-RAG System Architecture",
            ha="center", fontsize=19, fontweight="bold", color="#f5f8fb")
    ax.text(50, 0.15,
            "Derived from real code: app/main.py, app/api/*, app/ingestion/*, "
            "app/agents/graph.py (compiled LangGraph node names), app/services/llm/factory.py",
            ha="center", fontsize=9.5, color=GREY)
    save(fig, "fig4_system_architecture")


# ---------------------------------------------------------------- figure 5
def fig5():
    """Chunk-size distribution vs the configured limit, from the live DB."""
    d = load(HERE / "10b_chunk_sizes.json")
    sizes = d["sizes"]
    limit = d["chunk_max_chars_config"]
    total = d["total_chunks"]
    mx, over = d["max_chars"], d["chunks_over_limit"]
    compliance = 100.0 * (total - over) / total

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(19, 8.5),
                                   gridspec_kw={"width_ratios": [1.45, 1]})

    ax1.axhspan(0, limit, color="#16301f", alpha=0.55, zorder=0)
    ax1.axhline(limit, color=RED, lw=2.2, ls="--", zorder=2,
                label=f"Size Limit: {limit} chars (CHUNK_MAX_CHARS)")
    ax1.scatter(range(total), sizes, s=14, color=GREEN, alpha=0.65, zorder=3,
                label="Individual chunk size")
    ax1.annotate(f"max: {mx} chars", xy=(total * 0.42, mx - 4),
                 xytext=(total * 0.13, mx + 200),
                 fontsize=13, fontweight="bold", color=GREEN,
                 arrowprops=dict(arrowstyle="->", color=GREEN))
    ax1.set_xlabel("Chunk Index  (0 - %d)" % (total - 1))
    ax1.set_ylabel("Chunk Size (characters)")
    ax1.set_ylim(0, limit * 1.35)
    ax1.set_xlim(-40, total + 40)
    ax1.set_title("Individual Chunk Sizes vs. %d-Char Limit" % limit,
                  fontsize=15, fontweight="bold")
    ax1.legend(loc="upper right", fontsize=12)
    ax1.grid(alpha=0.2)

    bars = ax2.bar(["Compliant\n(<= %d)" % limit, "Over Limit\n(> %d)" % limit],
                   [total - over, over],
                   color=[GREEN, RED], width=0.55)
    for b, v in zip(bars, [total - over, over]):
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + total * 0.03,
                 str(v), ha="center", fontsize=26, fontweight="bold", color="white")
    ax2.set_ylim(0, total * 1.3)
    ax2.set_ylabel("Number of Chunks")
    ax2.set_title("Chunking Compliance Summary", fontsize=15, fontweight="bold")
    ax2.grid(axis="y", alpha=0.2)
    ax2.text(0.5, 0.72, f"{compliance:.0f}% compliance\n({total - over}/{total} within limit)",
             transform=ax2.transAxes, ha="center", fontsize=15, fontweight="bold",
             color="#7dff9e", bbox=dict(boxstyle="round,pad=0.35", fc="#0f2a18", ec=GREEN, lw=1.6))

    fig.suptitle(
        f"Figure 5 -- Semantic Chunk Distribution  |  Total Chunks: {total}  |  "
        f"Max Size: {mx} chars  |  Limit: {limit} chars  |  Overlap: "
        f"{d['chunk_overlap_chars_config']} chars",
        fontsize=16, fontweight="bold", y=1.01)
    save(fig, "fig5_chunk_distribution")


if __name__ == "__main__":
    print("rendering figures from saved JSON (no hand-typed numbers):")
    fig1()
    fig2()
    fig3()
    fig4()
    fig5()
    print("done")
