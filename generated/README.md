# Generated data

Everything here is rebuilt by code in this repo from the UCI Bank Marketing data (fetched and
hash-checked by `scripts/fetch_data.sh`). It is committed so the tests, CI and readers can see the
outputs without rebuilding. A test (`spike/tests/test_generated_data.py`) fails if a folder no
longer matches the parameters or the source data it was built from.

| Folder | What | Real or synthetic | Rebuild |
|---|---|---|---|
| `spike-v0.8/` | Hidden traits (including the financial background: loan payments, card, debt-to-income, late payments, why short), 32 past messages per customer, and responses to all 64 offers, for the 31,294 customers of the 2008–09 development block | **Synthetic** (generator v0.4.0, `sealed/params.json` v0.7: research-based rates, inertia gate, financial background) | `python -m spike.src.generator.cli` |
| `forest/` | Out-of-fold and 20 left-out bootstrap-forest predictions of the real outcome | Real (model output) | `python -m spike.src.forest_cli data/raw/bank-additional-full.csv generated/forest` |
| `simulator/` | Persona-type memberships and forest predictions standardized to cellular + mass | Real (model output) | `python -m spike.src.simulator.export data/raw/bank-additional-full.csv generated/simulator` |

**Hidden truth is included on purpose.** `spike-v0.8/traits.csv.gz` and the `p_accept` column of
`responses.csv.gz` are the synthetic answer key. The simulator and persona pipeline never read them;
import tests enforce that, the same way they keep out `sealed/`.

**Source data:** S. Moro, P. Rita and P. Cortez (2014), Bank Marketing, UCI Machine Learning
Repository, https://doi.org/10.24432/C5K306, licensed CC BY 4.0. The files here are derived from it.
