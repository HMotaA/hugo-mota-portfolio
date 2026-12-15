# Contracts

JSON Schemas (draft 2020-12) for every artefact that crosses a module line. Examples in `examples/` are
illustrative (values are not results) and must validate: CI runs `python -m src.validate_contracts` (written in T-006),
which checks every schema and every example. Change a schema only with its `schema_version` bumped and every
producer and consumer updated in the same PR.

| Schema | Produced by | Read by |
|---|---|---|
| `cell` | T-103 `src/cells.py` | crops, eval sets, reader data, router, agent `scan_cell` |
| `cell_read` | every reader (T-108–T-111, T-204) | M1 scorer, router, error budget |
| `run_result` | every scorer | results docs, site `ResultNumber`, cards |
| `explanation` | T-303 explainer | T-304 judge, site `CellInspector` |
| `answer` | M6 agent | M6 checker and eval, site chapter 8 |
| `site_table` | T-804 `make site-data` | site |
| `replay` | T-305 | site `PageReplay` |

`answer` keeps Remittance Desk's core fields (`answer_id`, `claims` with `citation_ids`, `citations`, `refused`)
so the two projects can share the answer component; citation kinds differ (`table_row`, `doc_section`,
`scan_cell`).
