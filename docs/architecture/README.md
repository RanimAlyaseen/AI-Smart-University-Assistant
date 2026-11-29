# AI Smart University Assistant: developer release V0.2.2

**Release date:** 29 November 2026.

**Status:** this is the architecture **design baseline for implementation**. It was accepted by the Principal Architect's Phase 3 review (internal score 95/100) with corrections PA-16 to PA-22, all of which are applied here. Architecture redesign stops with this release; the next step is implementation.

**What this release is not:**

* **No application code exists.**
* **No formal approval by the decision owner (Mustafa) is recorded.**
* **No official academic rule has been verified.**
* The language-model measurements (MEAS-01 to 08) and the environment checks (ENV-01 to 07) are **NOT EXECUTED**.

## 1. Canonical versions

If anything elsewhere disagrees with the files listed here, **this list wins**. Older copies in the project folders (`phase2/`, `phase3/`, earlier ZIPs) are historical only.

| Artifact | Canonical version | File in this release |
|---|---|---|
| Software Architecture Document | **SAD V0.2** (supersedes V0.1) | [Markdown](docs/source-markdown/SAD_V0.2.md) · [DOCX](docs/SAD_V0.2.docx) |
| Architecture Foundation and Technical Blueprint | **V0.2**, amended by the correction register V0.2.2 (§6.3 graduation steps 4 and 5 superseded by PA-18) | [Markdown](docs/source-markdown/Architecture_Foundation_and_Technical_Blueprint_V0.2.md) · [DOCX](docs/Architecture_Foundation_and_Technical_Blueprint_V0.2.docx) |
| Architecture Decision Register | **V0.2** (with the V0.2.1 notes on ADR-001 and ADR-020) | [Markdown](docs/source-markdown/Architecture_Decision_Register_V0.2.md) · [DOCX](docs/Architecture_Decision_Register_V0.2.docx) |
| Correction register and changelog | **V0.2.2** (PA-11 to PA-22; supersedes the V0.2.1 patch and the V0.2 validation report's gate results) | [Markdown](docs/source-markdown/Correction_Register_and_Changelog_V0.2.2.md) · [DOCX](docs/Correction_Register_and_Changelog_V0.2.2.docx) |
| Developer handoff checklist | **V0.2** (read together with the correction register §6, "Who must act") | [Markdown](docs/source-markdown/Developer_Handoff_Checklist_V0.2.md) · [DOCX](docs/Developer_Handoff_Checklist_V0.2.docx) |
| Traceability matrix | **V0.2** | [XLSX](docs/Architecture_Traceability_Matrix_V0.2.xlsx) |
| Rubric coverage checklist | **V0.2** (instructor headings 5.5 to 5.14) | [Markdown](docs/source-markdown/Rubric_Coverage_Checklist_V0.2.md) · [DOCX](docs/Rubric_Coverage_Checklist_V0.2.docx) |
| AI assistance and human verification register | **V0.2** | [Markdown](docs/source-markdown/AI_Assistance_and_Human_Verification_Register_V0.2.md) · [DOCX](docs/AI_Assistance_and_Human_Verification_Register_V0.2.docx) |
| REST API contract | **OpenAPI 0.2.2** (same shape as 0.2.1; documentation only) | [OpenAPI YAML](openapi/openapi.yaml) · [generator](gen/gen_openapi.py) |
| Database schema | **schema.sql V0.2** (unchanged) | [schema](database/schema.sql) · [smoke test](database/schema_smoke_test.sql) · [concurrency test](database/concurrency_test.py) |
| Import formats and synthetic data | V0.2 (synthetic, labelled) | [import formats](database/import-formats/) · [seed data](seed/) |
| Module boundaries | **15 import-linter contracts**: 19 module edges plus the W1 workflow | [contracts](contracts/importlinter.ini) · [generator](gen/gen_arch.py) |
| Executable domain specifications | **reference_impl V0.2.2** (GPA, graduation with the allocation witness, planner), 65 tests | [reference implementation and tests](reference_impl/) |
| UML diagrams | **V0.2**: CD-00 to CD-05, SD-01 to SD-08, SM-01 to SM-03, CMP-01, DEP-01 | [rendered UML](diagrams/uml/) (SVG and PNG) |
| Editable UML sources | V0.2 | [UML sources](uml-src/) (Graphviz `.dot`, sequence scripts, PlantUML exports) |
| Other architecture diagrams | V0.2.1 (module graph with W1), V0.2 (others) | [rendered diagrams](diagrams/) · [Graphviz sources](diagrams/src/) |
| Validation gate | [`tools/run_gate.py`](tools/run_gate.py). The run recorded on 29 Nov 2026 from this folder: **16 of 16 PASS** | [recorded output](build/gate_output.txt) · [machine-readable result](gen/gate_result.json) |
| Development tools | Dev database init, seed and mock server | `tools/init_dev_db.py`, `tools/seed_dev.py`, `tools/mock_server.py` |
| History (do not implement from these) | Phase 1 audit, the PA-01 to PA-10 register, CHANGELOG V0.2, Validation Report V0.2 | `docs/history/` |

## 2. Start here (by role)

| Role | Read | Then |
|---|---|---|
| Backend (Ahmad) | SAD §2, §3, §6; Blueprint §4 to §6; correction register §1 and §6 | Port `reference_impl/` with its tests; implement against `openapi.yaml` and `schema.sql` |
| Frontend (Mahmoud) | SAD §4 and §5 (every state the UI shows); `openapi.yaml` | `python tools/mock_server.py openapi/openapi.yaml 4010` |
| QA (Abdulilah) | SAD §5, §9, §11.4; traceability matrix | Port the tests; ATC-SEC and ATC-CON; ENV-06 and ENV-07 |
| Assistant (Raneem) | SAD §3.7, §4.6, §7; Blueprint §7 | MEAS-01 to 08, ENV-01, ENV-02 and ENV-05 |
| BA (Faisal) | AI register §3 (HV-03 to HV-05) | Verify the grade facts (including `not_eligible` credit), the 0911001 curriculum and the 2023–2024 cohort |
| PM (Mustafa) | SAD §10 and §11; rubric checklist | Approvals HV-01 and HV-02; the canonical repository |

## 3. Quick start

**Linux or macOS.** Windows PowerShell steps are in the correction register §4.

```bash
python3.12 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
docker run -d --name sua-pg -e POSTGRES_PASSWORD=devpass -p 127.0.0.1:5432:5432 postgres:16
export SUA_PG_ADMIN_DSN="host=localhost port=5432 user=postgres dbname=postgres" PGPASSWORD=devpass
python tools/init_dev_db.py --db sua_dev                       # creates the database and applies schema.sql
APP_ENV=development python tools/seed_dev.py "host=localhost port=5432 user=postgres dbname=sua_dev password=devpass" .
python tools/run_gate.py                                       # exit 0 only if every item passes
```

**Regenerating the derived files:**

| To regenerate | Command | Notes |
|---|---|---|
| UML | `cd uml-src && python gen_uml_dot.py && python build_uml.py` | Needs Graphviz; the PNGs also need Node and Playwright |
| Traceability matrix | `python uml-src/trace.py` | Needs openpyxl |

## 4. Rules that still apply

* Do not modify GitHub without explicit authorisation. The canonical repository is still to be chosen (ADR-019).
* Do not claim approvals, official rules, implemented features, model results or completed human verification that have not happened.
* PostgreSQL and Ollama are never exposed publicly. Do not set `OLLAMA_HOST=0.0.0.0`.
* Synthetic data only. The curriculum is labelled synthetic until Faisal verifies 0911001.
* Degraded assistant output is labelled **degraded**, never RAG.
