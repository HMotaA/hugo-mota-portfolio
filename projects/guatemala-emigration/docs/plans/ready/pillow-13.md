# Ready: Pillow 13.0.0 (question 13). The pin is changed on this branch; nothing is installed

Cost to undo: cheap. One `git revert` of the pin's commit restores everything; the image tests and `scripts/rehash_crops.py` would show a break.

**What changes:** the version in `requirements.in` and `requirements.txt`, so GitHub's Linux checks and anyone who builds the study get 13.0.0.

**What it fixes:** 43 of GitHub's 44 open alerts on Pillow (30 December 2026). The other one, on `ImageMath`, has no fix yet; the study does not use it.

**What stays:** the recorded hashes of the cell images, the rules that quote them, and `.venv` on the Mac, with 12.3.0.

**Checked with 13.0.0, from uv's cache:** the same pixels in all 148,898 images and the same input for the network. The numbers are in the build log, 30 December.
**Not checked:** the Linux build, before the first run on GitHub.

## Later, if Hugo wants it: the Mac too

When no fit is running (all worktrees share `.venv`), from the project folder:
```bash
bash scripts/pillow13.sh YES-FROM-HUGO ~/gtm-work/m1-work
```
It installs Pillow 13.0.0 in `.venv` only, cuts every crop again and rewrites the two hash lists. Two rules quote the first list's hash
(`prereg-extraction.md`, `prereg-reader.md`), so each would need a dated amendment. To install without new hashes, run only step 1 of the script.
**Why only `.venv`:** Streamlit 1.58.0, in the shared Anaconda, asks for Pillow below 13. The old census app uses Streamlit.
**How to undo:** `uv pip uninstall --python .venv/bin/python pillow` (12.3.0 shows through again), and `git revert` if the lists were rewritten.
