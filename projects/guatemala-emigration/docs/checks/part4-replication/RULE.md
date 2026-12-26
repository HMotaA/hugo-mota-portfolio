# Rule for the independent refit of the Part 4 logistic model

Committed before the real data are fitted. Date: 2026-12-26.

**Known beforehand.** The task brief said that the published fit (mgcv `bam`, fREML, `discrete = TRUE`) ended at a
wrong department variance while reporting convergence, that a corrected fit exists, and that the bad department
standard deviation (SD) is near 0.02. A comment in `src/part4_glm.R` says the same. The corrected value was not known,
and neither was any coefficient. File names in `docs/checks/part4-variance/` were seen in a folder and gate listing;
nothing in them was opened.

**Model.** Binomial logit on the cells of the 18 development departments: 7 categorical keys (treatment contrasts,
first level as reference), 12 municipal inputs, one normal intercept per department and one per `muni_2002`.

**Method.** Penalised Newton steps for all coefficients at fixed SDs; the two SDs maximise the Laplace-approximate
restricted likelihood (REML), l(b) - b'Sb/2 + log|S|/2 - log|H|/2 + (p/2) log(2 pi), without the binomial constants.
Search: Nelder-Mead on the log SDs from 5 starts (department, municipality): (0.02, 0.3), (1.5, 1.5), (0.5, 0.5),
(0.1, 1.0), (1.0, 0.05). Each start begins from zero coefficients.

**Secondary, labelled as such.** The same SDs by penalised quasi-likelihood (PQL), the approximation that mgcv's fREML
uses, to explain any small gap between a Laplace and a fREML answer.

**Accepted as an optimum** only if all 5 starts agree: criterion within 0.01 and SDs within 1%. If not, all are shown.

**Reported.** SDs, criterion at the optimum and at department SD 0.02 (municipality SD re-optimised), all fixed terms
with standard errors conditional on the SDs (inverse of H, as mgcv reports) and, beside them, errors that add the
uncertainty of the SDs; Holm over the 12 municipal inputs at 0.05 with two-sided normal p-values from the conditional
errors; the profile over the department SD from 0.02 to 2, and its interval at a drop of 1.92.

**Agreement with the correction** (judged after this fit is committed): department and municipality SD within 2%, every
coefficient within 0.1 of its standard error, every standard error within 2%, the same 12 Holm verdicts. Anything
outside is listed with its cause, or as "cause not found".

**Disclosed slip (13:04 to 13:07, before this commit).** A lint error stopped the commit command, and the real fit,
queued behind it, started without the commit. It was stopped after about 3 minutes. Its log held 76 bytes (one start's
result), which was not opened; no result had been read when this file, the code and the proof were committed. Only a
docstring and a line break changed in the code after that false start.
