# 06b_langgraph_mermaid.md

CMD: python -c "from app.agents.graph import get_compiled_graph; print(get_compiled_graph().get_graph().draw_mermaid())"  (cwd backend)

This is the REAL compiled graph exported by LangGraph, not hand-drawn.

```mermaid
%%{init: {'flowchart': {'curve': 'linear'}}}%%
graph TD;
	__start__([<p>__start__</p>]):::first
	query_understanding(query_understanding)
	modality_selection(modality_selection)
	authorization_context(authorization_context)
	adaptive_retrieval(adaptive_retrieval)
	evidence_verification(evidence_verification)
	response_generation(response_generation)
	safe_fallback(safe_fallback)
	explainability(explainability)
	__end__([<p>__end__</p>]):::last
	__start__ --> query_understanding;
	adaptive_retrieval --> evidence_verification;
	authorization_context --> adaptive_retrieval;
	explainability --> __end__;
	modality_selection --> authorization_context;
	query_understanding --> modality_selection;
	response_generation --> explainability;
	safe_fallback --> explainability;
	evidence_verification -.-> response_generation;
	evidence_verification -. &nbsp;additional_retrieval&nbsp; .-> adaptive_retrieval;
	evidence_verification -.-> safe_fallback;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc

```
