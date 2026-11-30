# Art directions (PR-1b, part 1)

Prototypes built with real spike data, published as private links for review, and the decision.

## Decision (user, 2026-11-30)

| Role | Choice | Prototype |
|---|---|---|
| **Opening moment** (landing page) | **Customer galaxy**: 31,294 real customers gather into ten coloured persona-type galaxies, raised to their real yes-rate on a log scale, with orbit rings at 5%, 10%, 20% and 40% | `galaxy.html` |
| **Persona-type gallery** | **A · 100 people**: each type as 100 figures, the ones who said yes filled | `options.html`, section A |
| **Simulator and offer builder** | **C · Rivers**: contacted → opened → said yes per channel; the mouth spreads into 200 futures; explains *why* a channel wins | `options.html`, section C |

Rejected, with reasons in `options.html` (assessment table): lab notebook and mission control (whole
directions), "the crowd" (a dot changed meaning mid-animation), B portraits (unreadable with real
values), D1 futures in 3D (the third axis repeats the other two).

## Files

| File | What |
|---|---|
| `galaxy.html` + `galaxy.json` | The opener prototype. Positions: membership-weighted blend of type anchors (real); height = log of the type's real yes-rate; disc spread and ring order are disclosed layout choices |
| `options.html` + `data.json`, `space.json` | Options A, B, C, D1, D2 on the same data, with the assessment |
| `notebook.html`, `mission.html`, `crowd.html` | The first three directions |
| `audit/` | `ui-audit` palette checks: token pairs and results |

**Data honesty:** persona types, sizes, memberships and "said yes" are real (UCI Bank Marketing,
2008–09). Open rates, futures and channel verdicts are **synthetic and preliminary** (the simulator
is not yet validated); every page labels them so.

To view locally: `python3 -m http.server` in this folder, then open `galaxy.html`.
