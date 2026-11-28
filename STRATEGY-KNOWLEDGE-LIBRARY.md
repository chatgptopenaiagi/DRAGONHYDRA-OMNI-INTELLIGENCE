# Strategy knowledge library

K01 stores an entry identity and append-only versions. Each entry identifies its domain, author, source, original claim, testable hypothesis, assumptions, method, evidence requirements and status. Publication dates stay null when unknown. The three video references reflect the operator's summaries. No video timestamps were supplied. Provenance and timestamps on historical observations remain distinct from a presenter's claim.

Search matches all specified whole-word terms using a case-folded inverted index, then filters the current version by domain, status and exact source. Related entries share indexed terms. The inspection view includes earlier versions, experiments, corrections and contradictions. Stored text is data. Editing requires the current version number, so concurrent stale edits receive a conflict.

Use `dragonhydra knowledge search --input query.json` with `{"query":"goals","domain":"sports"}`. The browser exposes the same filters. For a separate entry, edit the source, title and hypothesis in the library form and select “Create a separate entry.” A versioned edit retains the original reference in history. Export the selected entry or back up the complete library. Semantic retrieval remains optional future work. The tested local Qwen endpoint serves a coding model. The shipped search requires neither embeddings nor an external index.
