# Runbook: the Mac Studio (M1 Ultra, 64 GB), 24x7

## Lanes and the lock
| Lane | Jobs | Memory (approx.) |
|---|---|---|
| Coder | LM Studio Qwen 35B serving OpenCode briefs | 25–30 GB |
| Heavy reads / training | Qwen vision bulk reads (same LM Studio model), Vision OCR batches, CRNN training (MPS), explainer runs | 25–30 GB (Qwen) or 4–8 GB (training, OCR) |
| Data | DuckDB over the 2018 CSVs, spatial refits (T-P308), Part 4 fits (sklearn, per design-part4) | 8–20 GB |

- Coder and Qwen bulk reads share the one loaded model: never run both at once. Take `run/heavy.lock`
  (`flock`-style: a file holding the job name and PID; stale if the PID is gone) before any job in the first two
  lanes. Training and Vision OCR may run while the coder is idle; they also take the lock.
- The data lane runs any time, but not while training if free memory is under 12 GB (`vm_stat` check
  written into the job's own script; there is no shared helper yet).
- **Never load or unload LM Studio models** (the coder script's rule). If the expected model is not loaded, stop and
  report: Hugo may be using LM Studio for something else.
- Coder runs only through `scripts/run_coder.sh` (900 s timeout, clean-tree guard). ReelSaver: `scripts/lms_guard.sh` refuses to start coder runs while it works; bulk reads use the same guard.

## Night window
23:00–07:00 America/Guatemala (UTC−6). Bulk reads, training and the explainer run then. Each job is resumable
(append-only JSONL keyed by cell id; on restart skip done ids) and logs start, end, cells, seconds per 1,000, LM
Studio version, model id and file hash. A job not finished at 07:00 pauses and resumes the next night unless the
coder is idle.

## Training (M2)
`make train-reader` uses `torch.backends.mps`; falls back to CPU only for tests. Batch size 256, AMP off (MPS),
checkpoints every epoch to `models/reader/ckpt/` (ignored). Expected well under 1 hour per run; if a run exceeds 3
hours, stop it and record why.

## Python
Gates and the study use `/opt/anaconda3/bin/python3`, as `.gates` does. New packages (PyTorch and the T-003 list) go
in a project `.venv` made with `--system-site-packages` from that Python, only after Hugo's yes at S3. Record the
versions actually installed in `docs/plans/INSTALL.md` (T-003); never guess them.

## Paths
`config/paths.yaml` (ignored) from `make paths`. Raw 2018 CSVs are read in place, never copied into the repo.

## Disk
Crops about 75,000 × ~2 KB ≈ 150 MB plus 4.4-scale crops ≈ 600 MB; page renders ≈ 1 GB; all under `data/work/` or
`data/cells/crops/` (ignored). Check 10 GB free before M1.
