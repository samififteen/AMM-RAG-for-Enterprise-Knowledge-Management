# MANIFEST.md — every file in evidence/, its purpose, the command that made it, timestamp, SHA-256

Generated: 2026-10-21T13:36:48
Hash algorithm: SHA-256 (of the file content on disk at generation time).
`MANIFEST.md` itself is not listed (it cannot contain its own final hash).

| # | File | Made by (command / script) | Modified | Bytes | SHA-256 |
|---|---|---|---|---|---|
| 1 | `00_backend_understanding.md` | previous agent (Antigravity), committed by owner in 451d794 | 2026-10-20T12:52:19 | 18705 | `ca1414fc02a45ec56157b1ea4f55ea15c38706e7a35b945a0db22542034642d4` |
| 2 | `00_handoff_status.md` | written by the takeover agent (folder audit) | 2026-10-21T12:26:23 | 5019 | `42ca5590709be1501a636bdf291c7e697575291031be33a50e720aa554e92bd6` |
| 3 | `00_proof_plan.md` | previous agent (Antigravity), committed by owner in 451d794 | 2026-10-20T12:55:00 | 11892 | `73ac0241a6e5c0d8f52ddf374478be4a5a2d78ea19553b08cafb4df69560b5a4` |
| 4 | `01_environment/01a_env.md` | re-runs: python --version; pip list; psql; tesseract; ollama; curl :6333/:11434/:8000; docker ps | 2026-10-20T18:10:23 | 4071 | `722cda9aef2be7921c33922524da340013845d234571e4245ee0c7d1e03e2b73` |
| 5 | `01_environment/01b_pip_freeze.txt` | pip freeze (backend/.venv) - previous agent, values re-verified against pip list | 2026-10-20T17:40:42 | 2055 | `5a22af8e61eec0e5ede97759d7ba2535dfd658d03adb1f3f66d261bd1ca1689d` |
| 6 | `01_environment/01c_env_file_redacted.txt` | sed redaction of backend/.env (JWT_SECRET replaced) | 2026-10-20T18:07:47 | 780 | `94b88f8bb3fef2dc3da70e593021670e1cd09406572177f32cc731b3a1ad113a` |
| 7 | `01_environment/source_change_check.txt` | git status/diff/log compared with the Step 0 audit (start and end of collection) | 2026-10-21T13:36:48 | 3740 | `11f6f9d026f01114523e9068f6793aface543ad76848d3d7f20597e94c6e759a` |
| 8 | `02_tests/02_pytest_verbose.txt` | previous agent's pytest -v run (verified: same 161 passed) | 2026-10-20T17:43:38 | 16290 | `e8308dc1ee4d6a1de4cd7d69c8b0a1b213d0eaac052499727aee8e72e5df7300` |
| 9 | `02_tests/02a_pytest_verbose.txt` | cd backend && .venv/Scripts/python.exe -m pytest -v | 2026-10-20T18:09:53 | 16391 | `5174777bd9c2c4ae3316455e18b4804a9dfeb9cef2a7eb7a129f6abc432efa64` |
| 10 | `02_tests/02b_collect_only.txt` | cd backend && .venv/Scripts/python.exe -m pytest --collect-only -q | 2026-10-20T18:11:22 | 12953 | `df25bf91c09111204c0912eaca587ad1489cb853ed0816cfcb32064f216ef1c3` |
| 11 | `02_tests/02c_subset_runs.txt` | 8 separate runs: pytest tests/<file> -v (auth, rbac, permissions, agents, contradiction_detection, vector_store, extraction, chat) | 2026-10-20T18:13:12 | 4146 | `598bef286a36926ac0cb2278b33fd55ce43fb89b56ba58bebd28df8580c88536` |
| 12 | `02_tests/02d_per_file_counts.md` | derived by script from 02b_collect_only.txt vs the owner's 151-test baseline | 2026-10-20T18:12:02 | 938 | `67c509b9fa4e7e56a272ec3c1399a459d7b57e3292e468beb82fa7450df6cf0e` |
| 13 | `02_tests/02e_final_pytest_q.txt` | cd backend && .venv/Scripts/python.exe -m pytest -q (final recount) | 2026-10-20T18:58:51 | 1290 | `8041ef1b14d4117e085f2cb65fe984c76f3b0df19a4b9531099221f3ca104ee9` |
| 14 | `03_database/03_database.md` | previous agent: alembic current/history, table list, roles, \d+ of 3 tables, row counts | 2026-10-20T17:42:10 | 10276 | `4fdfb43dc0d4bedb798f3ce5e81b1502ba6820512f82841c95ecc1ab27989d95` |
| 15 | `03_database/03b_table_schemas_missing.txt` | psql \d+ messages / verification_results / agent_executions | 2026-10-20T18:10:47 | 4910 | `52fe2a0b3c31adc63d25a190e91dbbdde8d56c930be9eff1c9b8fd23ab94337c` |
| 16 | `03_database/03c_final_rows_snapshot.txt` | psql row counts (all 14 tables) + document/chunk/message/query samples (80-char truncate) | 2026-10-20T18:55:25 | 14694 | `b4fe61f089483325141ec5749794ef180bc0e824a92ce5a654dbc37d522c6775` |
| 17 | `04_ingestion/04_extras_run.log` | run log of _04_extras.py | 2026-10-20T18:16:20 | 1087 | `eed9447190d0c527b4fae40fc9cb40b941cd088e3bfb2c1e559883aeb008a509` |
| 18 | `04_ingestion/04_ingest_run.log` | previous agent: _ingest.py (uploads + validation of the 5 sample docs) | 2026-10-20T17:44:10 | 2186 | `a0c1be13901410eb4ebe4339f11a50a88b071d2ec1e05ff1e08a7d9851e4ff62` |
| 19 | `04_ingestion/04_reindex_run.log` | previous agent: _reindex.py | 2026-10-20T17:45:19 | 2032 | `b97f00c9dc6a92d7788b9a662ae1249bfe95cee6aa0e7ee61f72c008db73fa86` |
| 20 | `04_ingestion/04a_register_login.json` | _ingest.py: register/login, 5 sample uploads, validation probes | 2026-10-20T17:43:47 | 399 | `ef36b88bf11cda0a6cb993e5ca4a3a232651d9239b7b52cff11d0b8d18a05dad` |
| 21 | `04_ingestion/04b_upload_responses.json` | _ingest.py: register/login, 5 sample uploads, validation probes | 2026-10-20T17:43:48 | 2956 | `ad9f1d203fa3c33f295be92d206cfb5ed4fd6e5cea56744f1d60456e5b54eb0a` |
| 22 | `04_ingestion/04c_status_after_ingestion.json` | _ingest.py: register/login, 5 sample uploads, validation probes | 2026-10-20T17:44:10 | 4633 | `19cb7a4a780bdfbc97a0bd316b4be96ecb1a64ef07f0dd0aa5f595c75dfd9a57` |
| 23 | `04_ingestion/04d_chunk_summary.json` | _ingest.py: register/login, 5 sample uploads, validation probes | 2026-10-20T17:44:10 | 1282 | `f1aaacfe27a500ef305378f971d9c8c9e1a49ea954f56b35ee0cb023f6cc29a4` |
| 24 | `04_ingestion/04e_bad_extension.json` | _ingest.py: register/login, 5 sample uploads, validation probes | 2026-10-20T17:44:10 | 95 | `2d7a892210bfbccb3e6d9ac670943f03abeaab3c4afdba3eca89cdc03a3db72f` |
| 25 | `04_ingestion/04f_empty_file.json` | _ingest.py: register/login, 5 sample uploads, validation probes | 2026-10-20T17:44:10 | 86 | `5aba4db0228afbf81e55bbca53dbf072fcdd60b4038657722b8121a1254ec5c6` |
| 26 | `04_ingestion/04g_content_mismatch.json` | _ingest.py: register/login, 5 sample uploads, validation probes | 2026-10-20T17:44:10 | 521 | `a4660414137a80e923ed46df390821e7b06ca9856facb8dd842241918e3c166c` |
| 27 | `04_ingestion/04g_content_mismatch_status.json` | _ingest.py: register/login, 5 sample uploads, validation probes | 2026-10-20T17:44:10 | 456 | `42b87708ed986b22f26b6ea4ade1c35df41618610f1b8651a753f615186834fc` |
| 28 | `04_ingestion/04i_chunk_summary_after_reindex.json` | _reindex.py: rebuild embeddings with BGE, re-check Qdrant | 2026-10-20T17:45:19 | 1302 | `31fd21a59a8c50cd6709cdd143609132c94ece19e92818651e44d787e6a240b4` |
| 29 | `04_ingestion/04j_qdrant_collection.json` | _reindex.py: rebuild embeddings with BGE, re-check Qdrant | 2026-10-20T17:45:51 | 915 | `6ad5698e94da61b38d0b7cac97f46f60e1051dd7a1147e15556898cffa84f9db` |
| 30 | `04_ingestion/04k_format_matrix.json` | _04_extras.py: build+upload 6 real inputs, poll to COMPLETED, fetch chunks | 2026-10-20T18:16:16 | 7684 | `dbc13ad28d39a747ac57b5ac1697e7ef49d2d3acfd714cc9b0b8911f3924f697` |
| 31 | `04_ingestion/04l_ocr_proof.json` | _04_extras.py: OCR proof (pixel-only text found in extracted chunks) | 2026-10-20T18:16:16 | 2738 | `8de8f5d1eef8b09a545c7644091ddade4b1d968dd5bdeaef029c587cd7e2886b` |
| 32 | `04_ingestion/04m_reverification.json` | _04_extras.py: re-fetch the first run's 5 docs; compare chunk counts to 04d | 2026-10-20T18:16:16 | 2456 | `6325bc7ca431da4729aa1d0e99d19cb7b8c77673ce3f4b2e4143f0500bb631c8` |
| 33 | `04_ingestion/04n_oversized_file.json` | _04_extras.py: 51 MiB upload -> HTTP 413, temp file deleted | 2026-10-20T18:16:17 | 248 | `63d112a37c15c1619450506a5c14c96539ad3a568e5f7b0516c7cdc4a26231b3` |
| 34 | `04_ingestion/04o_qdrant_collection_live.json` | qdrant_client.get_collection('enterprise_knowledge') | 2026-10-20T18:16:20 | 1651 | `7f09a93da544b0cb54826008fc38266029170b00c0b2c38ffc7ca2364d38e150` |
| 35 | `04_ingestion/04o_qdrant_payloads_no_vectors.json` | qdrant_client.scroll(with_vectors=False), 3 real points | 2026-10-20T18:16:20 | 110 | `4d22bc2031417a9bbead0cbed5cc9d8b78c5b6865383a7c165243d9f9dee5823` |
| 36 | `04_ingestion/_04_extras.py` | previous agent's _ingest.py / _reindex.py, or _04_extras.py (see filename) | 2026-10-20T18:15:05 | 11371 | `cab09387421618245deb4be667a6eccec378374154516a026b585b10c0ed8562` |
| 37 | `04_ingestion/_ingest.py` | _ingest.py: register/login, 5 sample uploads, validation probes | 2026-10-20T17:43:46 | 5094 | `5d75e33f84e58f6d583e9b8c3c74f93b46fb841ce103067ae07eeccacdec00ec` |
| 38 | `04_ingestion/_reindex.py` | _reindex.py: rebuild embeddings with BGE, re-check Qdrant | 2026-10-20T17:45:16 | 1866 | `fc39331c42f5f4c47402d9f188bc15301210013fc1eb40921d0b5a73a23ba6da` |
| 39 | `04_ingestion/inputs/budget_2026.xlsx` | generated by _04_extras.py (PyMuPDF / python-docx / python-pptx / openpyxl / Pillow) | 2026-10-20T18:15:25 | 5427 | `6a19ced200b5a00bd18768b5d4f277c314977997be4de7a370d0fb2a40827436` |
| 40 | `04_ingestion/inputs/expense_limits.docx` | generated by _04_extras.py (PyMuPDF / python-docx / python-pptx / openpyxl / Pillow) | 2026-10-20T18:15:25 | 36809 | `895d97f89c8a396cd7943051214c597db71020e4b78f618d9c45f2ac52b0e821` |
| 41 | `04_ingestion/inputs/scanned_notice.pdf` | generated by _04_extras.py (PyMuPDF / python-docx / python-pptx / openpyxl / Pillow) | 2026-10-20T18:15:25 | 810788 | `a1b4f0ae898f8eb5cbdd64687b08c23fe0d4169692b3f51c46341f5e80be80c9` |
| 42 | `04_ingestion/inputs/security_awareness.pptx` | generated by _04_extras.py (PyMuPDF / python-docx / python-pptx / openpyxl / Pillow) | 2026-10-20T18:15:25 | 32950 | `b0df1abe79f549e771bbfee66daae7a84cf215efbe926c22038e652ee564ce7c` |
| 43 | `04_ingestion/inputs/table_report.pdf` | generated by _04_extras.py (PyMuPDF / python-docx / python-pptx / openpyxl / Pillow) | 2026-10-20T18:15:25 | 3498 | `3b293be89c99a136569767322410f2e97aea6ba0eb6d6db1fdb00c9da16693ae` |
| 44 | `04_ingestion/inputs/visitor_notice.png` | generated by _04_extras.py (PyMuPDF / python-docx / python-pptx / openpyxl / Pillow) | 2026-10-20T18:15:25 | 12012 | `9985f6b652aa044bb36344a781c139030ce8dfc538ef0f44c4bf1a8600706a94` |
| 45 | `05_access_control/05_access_control.json` | _05_access.py: GET/search/chat before+after grant+revoke, manager 403s, admin 403/200 | 2026-10-20T18:26:42 | 4557 | `a0d57aadb734ffb6aa34ad7d07e0d7243db34925954e8e449eaecc320d3bde2a` |
| 46 | `05_access_control/05_access_run.log` | run log of _05_access.py (clean re-run) | 2026-10-20T18:26:42 | 633 | `1f573f5112aaf48d05c978ebe70731b1410f5ab4dcc676aa7749101808e17b76` |
| 47 | `05_access_control/05b_probe_full.json` | _05_probe.py: full after-grant chat JSON + Qdrant allowed_roles filter proof | 2026-10-20T18:23:57 | 9429 | `b5ac9d656463963fc03d610db0c262c2f7e527e69dbd8c7e5eff23d11eceea78` |
| 48 | `05_access_control/_05_access.py` | script written and run by the takeover agent (see that folder's run log) | 2026-10-20T18:25:59 | 9220 | `73456512752791524d80bc02fefeae9ee197461d55da4f980187fb22dee85917` |
| 49 | `05_access_control/_05_probe.py` | script written and run by the takeover agent (see that folder's run log) | 2026-10-20T18:23:20 | 2963 | `c90bafb2b43799e3d99e29096e43a09400b4bcf8221a6ae00787d7a3c6f96693` |
| 50 | `05_access_control/_access.py` | script written and run by the takeover agent (see that folder's run log) | 2026-10-20T17:47:26 | 6312 | `2197b514c961d88305863aadbfa00777008e72f92982acc267e7e92452b9e651` |
| 51 | `06_agent_pipeline/06_pipeline_run.log` | run log of _06_pipeline.py | 2026-10-20T18:28:46 | 1770 | `bae0059ad93f7a75e042041cb99979c4bb7ca690dda37c5e511d805ff9675402` |
| 52 | `06_agent_pipeline/06a_pipeline_results.json` | _06_pipeline.py: 8 questions x {baseline, amm_rag}, FULL response JSON each | 2026-10-20T18:28:40 | 61690 | `1d5b6795a3fb3449ca3ad6037160519e81846adf26937d8595fafb9f0723df2c` |
| 53 | `06_agent_pipeline/06b_langgraph_mermaid.md` | python -c 'from app.agents.graph import get_compiled_graph; ...draw_mermaid()' | 2026-10-20T18:28:45 | 1344 | `085aa9c884d2300ae852efabcafd2eb087b214d45a5c27411376a53007c9a9d7` |
| 54 | `06_agent_pipeline/06c_conversations.json` | _06c_conversations.py: conversation list/detail + follow-up + 404 for other user | 2026-10-20T18:31:25 | 6538 | `e0a3f1b28ee0d503bc2a523af13c933d701115aac1cae19c12d7bf44b8414e45` |
| 55 | `06_agent_pipeline/06d_per_question_table.md` | built by _06_pipeline.py from 06a (no hand typing) | 2026-10-20T18:28:40 | 3035 | `f55e2f3062e6ddf216faa73072379d6cbce1366fc7d296d82b70ec15f9f48d5d` |
| 56 | `06_agent_pipeline/_06_pipeline.py` | script written and run by the takeover agent (see that folder's run log) | 2026-10-20T18:31:02 | 10483 | `b2240a22763f66ff097350d8df7b3714489c7e3a2264abb51e34c8b41fc9621b` |
| 57 | `06_agent_pipeline/_06c_conversations.py` | script written and run by the takeover agent (see that folder's run log) | 2026-10-20T18:31:03 | 3764 | `db96da26bdf08b18c1101f9dcbcf96afc93cf3490bab96569c26d71646afed21` |
| 58 | `07_evaluation/07_eval_run1.log` | python -m app.evaluation.run_evaluation (run 1 of 2) | 2026-10-20T18:34:28 | 1068 | `5d6d636f0b6d17d723d986091811b1fa6fd447dd04e24695b96874020e4cb161` |
| 59 | `07_evaluation/07_eval_run2.log` | python -m app.evaluation.run_evaluation (run 2 of 2) | 2026-10-20T18:52:15 | 1025 | `13dc4c474b74383737c946dc553f4c3771bd5cd5dd0fa0cf57591924eab4aa45` |
| 60 | `07_evaluation/07a_report_run1.json` | copy of data/evaluation/report.json after run 1 | 2026-10-20T18:36:22 | 31078 | `7360da51e24142e12ec34fb162868f061695b3ae541f63d519f7ce45ca0d7416` |
| 61 | `07_evaluation/07a_report_run1.md` | copy of data/evaluation/report.md after run 1 | 2026-10-20T18:36:22 | 2463 | `4ff723655a0bc8eafd1bb129ef50dc224c8a988e744c0e1981a939a4085ecd1b` |
| 62 | `07_evaluation/07b_report_run2.json` | copy of data/evaluation/report.json after run 2 | 2026-10-20T18:55:25 | 30927 | `6c205f0e576230a212718447ead57f59d1517009afb4b22b783b308860964850` |
| 63 | `07_evaluation/07b_report_run2.md` | copy of data/evaluation/report.md after run 2 | 2026-10-20T18:55:25 | 2463 | `648c687466e7d9a05f1e88beaf3aba0f97ad172f300ae34e1234af7ec5262cfb` |
| 64 | `07_evaluation/07c_reproducibility.md` | written by the takeover agent from 07a vs 07b | 2026-10-20T18:56:24 | 2880 | `96d4085ffa9f3a6068cd3f6e341b54f7f4a61fa194bed38709737ada05416785` |
| 65 | `07_evaluation/_originals_before_run/report_committed_version.json` | pre-session report.json (offline-provider run, 2026-10-04) copied before run 1 | 2026-10-20T18:27:57 | 25092 | `fda5a2563bf451720c9d96ced51919529c534859a5517044fec5e629a6511fe3` |
| 66 | `07_evaluation/_originals_before_run/report_committed_version.md` | pre-session report.md (offline-provider run, 2026-10-04) | 2026-10-20T18:27:57 | 2710 | `9235f8646225cc0e7b407b7ad1dccd8b768d1fd93f8882ed1e25b916a47e5f80` |
| 67 | `08_charts/08_charts_run.log` | run log of make_charts.py | 2026-10-20T18:54:24 | 572 | `b850cbd3480ea6bdd92e8fc0a9268303ec2efa67134a9ecb85aff877729289d9` |
| 68 | `08_charts/08a_real_metrics.png` | make_charts.py (matplotlib), built from 07a_report_run1.json + 06a_pipeline_results.json | 2026-10-20T18:54:21 | 88471 | `399d1bff9251423694c561fe8111f4dd0956ce2d1327745d6427393dcfae742a` |
| 69 | `08_charts/08a_real_metrics.svg` | make_charts.py (matplotlib), built from 07a_report_run1.json + 06a_pipeline_results.json | 2026-10-20T18:54:21 | 53922 | `0a70572043e0a6632c4b61f55a44a392b9e90887f58ee05e2b5e9a78c1ef7305` |
| 70 | `08_charts/08b_proxy_metrics.png` | make_charts.py (matplotlib), built from 07a_report_run1.json + 06a_pipeline_results.json | 2026-10-20T18:54:21 | 80125 | `ef604855fb2694cc9247f8e18948341c4573f165a7decb53793c93d5de350791` |
| 71 | `08_charts/08b_proxy_metrics.svg` | make_charts.py (matplotlib), built from 07a_report_run1.json + 06a_pipeline_results.json | 2026-10-20T18:54:21 | 52497 | `043742cc4d959785552c7ff72dd8692a168bea91a6db7b43eb986c8dbca141d2` |
| 72 | `08_charts/08c_confidence_per_question.png` | make_charts.py (matplotlib), built from 07a_report_run1.json + 06a_pipeline_results.json | 2026-10-20T18:54:22 | 113343 | `b61a6a8b33d4b9d8dcfbdb0a74bd65a7f839b52783f8cb7aae45cff3de632340` |
| 73 | `08_charts/08c_confidence_per_question.svg` | make_charts.py (matplotlib), built from 07a_report_run1.json + 06a_pipeline_results.json | 2026-10-20T18:54:22 | 59142 | `0f49a53eacfe7b8cb6f0a6e6b87701545ee64356492d4d7dbd3676964118c677` |
| 74 | `08_charts/08d_confidence_signal_breakdown.png` | make_charts.py (matplotlib), built from 07a_report_run1.json + 06a_pipeline_results.json | 2026-10-20T18:54:23 | 115865 | `626e0a60c6f710b79ff3e8f256ef4072993da0649d6deb198fdc13f734dfe801` |
| 75 | `08_charts/08d_confidence_signal_breakdown.svg` | make_charts.py (matplotlib), built from 07a_report_run1.json + 06a_pipeline_results.json | 2026-10-20T18:54:23 | 63170 | `9626dc8dbb5a9e762aac21c169c3f38e0dee78bcf839e7aa54d13a679e8831a0` |
| 76 | `08_charts/08e_latency_per_question.png` | make_charts.py (matplotlib), built from 07a_report_run1.json + 06a_pipeline_results.json | 2026-10-20T18:54:23 | 119422 | `3ec4c37ecf7ab6d2b93e80a2bb5bf63e064015aad1e8c1620767a0d5f7decea0` |
| 77 | `08_charts/08e_latency_per_question.svg` | make_charts.py (matplotlib), built from 07a_report_run1.json + 06a_pipeline_results.json | 2026-10-20T18:54:23 | 60631 | `f60718d66457adda756f2a1f55b8c821a237a1a7ff8cb94c6f12979bbc808afc` |
| 78 | `08_charts/make_charts.py` | chart script (matplotlib only), reads 07a_report_run1.json + 06a_pipeline_results.json | 2026-10-20T18:53:45 | 6933 | `3a052d8f0f335d6cdd694c9c6f2bc4e94288a72fce0b3ea1fc3856f565716fe0` |
| 79 | `09_frontend/09_screenshots_run.log` | run log of _09_screenshots.js + the 09e re-run (_09e_panel.js) | 2026-10-21T12:24:56 | 1211 | `a27215e6299666fb4f7f2bce39c354d512a2504ba604f78a081f848cf40f543a` |
| 80 | `09_frontend/09a_login.png` | _09_screenshots.js (Playwright, production build on :3000) | 2026-10-20T18:41:51 | 144895 | `af56a5c7f2721f9b3f4b18e43435f85b352750bbb7d0a5369e1d705dfa6e412d` |
| 81 | `09_frontend/09b_register.png` | _09_screenshots.js (Playwright, production build on :3000) | 2026-10-20T18:41:51 | 182862 | `66a63385c1a9f1a948d1f5c906b6778d4ace43598b376e761963b58463169c23` |
| 82 | `09_frontend/09c_documents.png` | _09_screenshots.js (Playwright, production build on :3000) | 2026-10-20T18:41:56 | 200332 | `f7981b0ae6d213335cdde2170f53654ada9f4b63dc1c73d7e1bd95c783399d97` |
| 83 | `09_frontend/09d_chat_withheld.png` | _09_screenshots.js (Playwright, production build on :3000) | 2026-10-20T18:41:58 | 152846 | `40589060648472c19091db6dcb774f4c56db5a8f3e00d0c299026af888b1445f` |
| 84 | `09_frontend/09e_chat_evidence_panel.png` | _09e_panel.js (corrected selector re-capture; run log in 09_screenshots_run.log) | 2026-10-21T12:23:55 | 211233 | `4d44d238099a873ff12251ed977ce9740e186576d694c5b6de548c7154699003` |
| 85 | `09_frontend/09f_chat_real_answer.png` | _09_screenshots.js (Playwright, production build on :3000) | 2026-10-20T18:42:25 | 161874 | `e1fd0bff8a62a24be5c3d4a72c9d6c0b6464550ef4c6daa74789507b6cca6290` |
| 86 | `09_frontend/09g_admin.png` | _09_screenshots.js (Playwright, production build on :3000) | 2026-10-20T18:42:30 | 182817 | `d3e8cef91954c13c7f355e66229addc6aaefc5038f536aa72e76e93a891d118a` |
| 87 | `09_frontend/_09_screenshots.js` | Playwright script (playwright-core, --no-save) against :3000/:8000 | 2026-10-20T18:41:24 | 4702 | `a6289b87ea1706e0754f8235ad38ba74e40d8cd944ebba4b0a7bcfb93938830f` |
| 88 | `09_frontend/_09e_panel.js` | re-capture script for 09e with the corrected bubble selector, run against :3000/:8000 | 2026-10-21T12:21:36 | 3559 | `ac5360524654f4209572fe3f27386830fd19322172455aef45a3f9057a1ce21f` |
| 89 | `09_frontend/_backend_8000.log` | nohup .venv/Scripts/python.exe -m uvicorn app.main:app :8000 (server log for the 09e re-run) | 2026-10-21T12:37:02 | 4305 | `0195e9ddbcbfa9aaf712a8a5c205c22e7544950ced343e602f8c0f39cba103a0` |
| 90 | `09_frontend/_frontend_3000.log` | PORT=3000 nohup npm run start (server log for the 09e re-run) | 2026-10-21T12:19:23 | 193 | `7a3519ad37874f903b53d600b748b9a3f3774e100d3917dc8954451878207489` |
| 91 | `09_frontend_build.log` | cd frontend && npm run build (EXIT 0, 9 routes) | 2026-10-20T18:35:04 | 854 | `d77a4eed951176b5e143dc29f7a2436d04fc69375aae676a21369229b70c3b6e` |
| 92 | `09_frontend_server.log` | cd frontend && PORT=3000 npm run start | 2026-10-20T18:40:32 | 196 | `3ee2a3f882b0fddff909b03e8cd525f3378061840e4845408595ceee01c4c490` |
| 93 | `10_figures/10a_db_stress.json` | _10_stress.py: 25 parallel GET /api/documents round-trips (status + latency each) | 2026-10-21T12:37:02 | 2408 | `720d5a796aef10c519e68fe5932359d9946e9cf2ad155d3d3859be828037777c` |
| 94 | `10_figures/10b_chunk_sizes.json` | _10_chunk_sizes.py: all chunk lengths + CHUNK_MAX_CHARS/OVERLAP from app.core.config | 2026-10-21T12:38:44 | 18100 | `f960fdb3ade39b1dd3e1d69c8319c895a0086db37f124a0e7f7c836285eacf95` |
| 95 | `10_figures/10c_figures_run.log` | run log of make_figures.py (4 runs; layout fixes noted) | 2026-10-21T13:00:44 | 462 | `ff5db9a21fa11c06080503e3efe72c627b965520b36d3b292ea75992d3d94072` |
| 96 | `10_figures/_10_chunk_sizes.py` | (cwd backend) SELECT length(content) FROM document_chunks JOIN documents (live DB) | 2026-10-21T12:39:12 | 2193 | `b49bd3a10d52b449c5c8121682de49a53eeccc796fb19124115098f1927f0f01` |
| 97 | `10_figures/_10_stress.py` | 25-concurrent-request stress test against the live API (login in-memory, no token saved) | 2026-10-21T12:36:43 | 2433 | `f478ccba9388a77d689e129f8a4ed89c9b7fbcbc773c65cf094d63b89bb3da80` |
| 98 | `10_figures/fig1_format_compatibility.png` | make_figures.py (matplotlib), built from 04k+04d (formats), 07a (evaluation), 10a (stress), 10b (chunks) | 2026-10-21T13:00:36 | 210066 | `5fd2f92ee07eea749d2e8fdcbfbe415fb211c84da28a4c4a797a4f8805b8e9e7` |
| 99 | `10_figures/fig1_format_compatibility.svg` | make_figures.py (matplotlib), built from 04k+04d (formats), 07a (evaluation), 10a (stress), 10b (chunks) | 2026-10-21T13:00:36 | 84239 | `9a175bc8e372567c5cc78c997a8a5d64fae486703e91ae5331b638bd5ed8d118` |
| 100 | `10_figures/fig2_rag_performance.png` | make_figures.py (matplotlib), built from 04k+04d (formats), 07a (evaluation), 10a (stress), 10b (chunks) | 2026-10-21T13:00:38 | 240777 | `458416360df52bb22909b8d0408ff6fe259138dd8148d80ddbe5b3b69e8ff3f0` |
| 101 | `10_figures/fig2_rag_performance.svg` | make_figures.py (matplotlib), built from 04k+04d (formats), 07a (evaluation), 10a (stress), 10b (chunks) | 2026-10-21T13:00:38 | 113642 | `c8214cc8a6fc93af1a8fab7fd1de37e323d6177ff40980079a2c7a5ee3abfab3` |
| 102 | `10_figures/fig3_db_stress_latency.png` | make_figures.py (matplotlib), built from 04k+04d (formats), 07a (evaluation), 10a (stress), 10b (chunks) | 2026-10-21T13:00:39 | 233240 | `c68cf4ece08be7b2517a58a009e7fe568d1f8d97158f7141e90184b599a08ea6` |
| 103 | `10_figures/fig3_db_stress_latency.svg` | make_figures.py (matplotlib), built from 04k+04d (formats), 07a (evaluation), 10a (stress), 10b (chunks) | 2026-10-21T13:00:40 | 89903 | `85921795cafb1904df0dd0d540f8bc3887cf005100f0c7fc31fae34772daa479` |
| 104 | `10_figures/fig4_system_architecture.png` | make_figures.py (matplotlib), built from 04k+04d (formats), 07a (evaluation), 10a (stress), 10b (chunks) | 2026-10-21T13:00:41 | 559129 | `41b923a7551ff1c1fefb58e48628e93fa71fc51635275f444361d2b0b733201c` |
| 105 | `10_figures/fig4_system_architecture.svg` | make_figures.py (matplotlib), built from 04k+04d (formats), 07a (evaluation), 10a (stress), 10b (chunks) | 2026-10-21T13:00:42 | 216819 | `e062fd8f85bcb7188c2121145d924d2c990964f2cc059e7ca43f76f34b170687` |
| 106 | `10_figures/fig5_chunk_distribution.png` | make_figures.py (matplotlib), built from 04k+04d (formats), 07a (evaluation), 10a (stress), 10b (chunks) | 2026-10-21T13:00:43 | 379337 | `a32fa68774c275b2f0fcec4e47e5de79e82972cf1f5363519538a6829b1ed055` |
| 107 | `10_figures/fig5_chunk_distribution.svg` | make_figures.py (matplotlib), built from 04k+04d (formats), 07a (evaluation), 10a (stress), 10b (chunks) | 2026-10-21T13:00:44 | 358033 | `88ed606f7fef0351de8f9afa73bd24f5c1fecc323801659ebfcc17d6513b9253` |
| 108 | `10_figures/make_figures.py` | chart script (matplotlib only): reads 04k+04d, 07a, 10a, 10b -> renders fig1-fig5 | 2026-10-21T13:00:33 | 20243 | `4240b05a12a37757e04b99d29e42f5f9a160eaa95b7452032be1fef3f64d0908` |
| 109 | `_manifest_gen.py` | this generator script | 2026-10-21T13:03:28 | 11910 | `74df14f2be2708550e4884a5fb7fceeec73b9ca746260e0269c20e17551a7409` |
| 110 | `_quarantine/01a_env_1740_superseded.md` | moved there by the takeover agent (see 00_handoff_status.md quarantine log) | 2026-10-20T17:41:28 | 2112 | `581f1a0130dad1c5e3d50ed62c5c12eb145fab631a510d54c27f20eba906bd57` |
| 111 | `_quarantine/04h_ingest_user.json` | moved there by the takeover agent (see 00_handoff_status.md quarantine log) | 2026-10-20T17:44:10 | 669 | `372c81e04d918dfb2c04310c4ea8fed7e9e6d54c16b8cebc2e5d6e25a04012f8` |
| 112 | `_quarantine/05_access_control.json` | moved there by the takeover agent (see 00_handoff_status.md quarantine log) | 2026-10-20T17:47:56 | 3015 | `d33253eaf5eda80d03fcc29447adae74dd0e25d0d1ee1babedec0cdd1dd543f8` |
| 113 | `_quarantine/05_user_tokens.json` | moved there by the takeover agent (see 00_handoff_status.md quarantine log) | 2026-10-20T17:47:29 | 1566 | `682965b0c50a0b4511d68aab1c68646a60651e3bdc198749f7d6677ada9be629` |
| 114 | `_quarantine/06_pipeline_run.log` | moved there by the takeover agent (see 00_handoff_status.md quarantine log) | 2026-10-20T17:48:57 | 2036 | `af5f2e126342967b751790b0121d9e07111689faea76bfc17114450ea20ffcb2` |
| 115 | `_quarantine/09e_chat_evidence_panel_DUPLICATE_OF_09d.png` | first _09_screenshots.js run: click selector matched 0 nodes, frame identical to 09d (kept for honesty) | 2026-10-21T12:21:45 | 152846 | `40589060648472c19091db6dcb774f4c56db5a8f3e00d0c299026af888b1445f` |
| 116 | `_quarantine/_pipeline.py` | moved there by the takeover agent (see 00_handoff_status.md quarantine log) | 2026-10-20T17:48:34 | 4979 | `3ef10281b2ec6269ee8e36db8055d44c36c12bdc6bac6500fd334feaa45aaae0` |
| 117 | `CHANGES_BY_PREVIOUS_AGENT.md` | written by the takeover agent (git audit: status/diff/log/ls-tree/reflog) | 2026-10-20T18:02:06 | 6229 | `0b947d453e90e0c8492cdb25b885e4e995b192d0f2f881d8cd233d6f17fc14a0` |
| 118 | `README.md` | written by the takeover agent | 2026-10-21T13:04:13 | 8866 | `56ae63cfdd6cc91f6b169b1bc7a7abaadd4e09cf09da83499d1cc800fe98641d` |

## Not tested or not reached

- **Full-stack `docker compose up --build`** (backend + frontend images): not executed on this machine. The backend (uvicorn) and frontend (`next start` production build) were run natively; the three infra containers (Postgres/Qdrant/Redis) were run via Docker as usual.
- **`gemini` and `openai_compatible` LLM providers against real endpoints:** not exercised (no API keys on this machine). Only their clean-failure paths are covered, by `test_llm_providers.py`.
- **Celery/Redis async ingestion:** not wired in the code (ingestion uses FastAPI `BackgroundTasks`) — nothing to test.
- **Server-side JWT revocation:** does not exist (stateless JWT by design).
- **LLM-as-judge metrics:** not implemented; the answer-relevance and hallucination metrics are explicitly PROXY.
- **Semantic (prose) contradiction detection:** not implemented; only numeric-claim conflicts are detected (this is what the 06/07 contradiction evidence shows).
- **Feedback endpoints/UI:** the `feedback` table exists but is unused — verified 0 rows; no endpoint to test.
- **Non-Chromium browsers:** the 09 screenshots were taken in Chromium only (the cached Playwright browser).
- **Load/concurrency behaviour:** single-user sequential runs only.
- **Earlier expectation "high confidence may not be reachable":** it WAS reached in this session (q8, confidence 0.865, with real BGE embeddings) — recorded in 06d rather than hidden, but it also exposed the no-similarity-threshold weakness described in README limit #6.

## Note on file encodings

Several `.log`/`.txt` files produced by running Python scripts from Git Bash on Windows are UTF-16LE (the Windows console codepage); they read correctly with `iconv -f UTF-16LE -t UTF-8` or in Windows editors. They are kept byte-exactly as produced — no post-editing.
