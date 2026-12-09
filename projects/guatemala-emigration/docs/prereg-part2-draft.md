# Pre-registration draft, part 2: causal diagram and fixed values (DRAFT v2, 2026-12-08)

**Status: a draft for Hugo's review; it binds nothing.** The rules bind only when Hugo approves them and they are
committed as the pre-registration (plan §5). v2 applies a cold review (3 blockers, 5 major, 5 minor findings; §7).

**Disclosure (plan §5 step 0 says "drawn before any data is opened"):** this diagram was drawn after the data audit,
which read the 2002 inputs, the 2018 geography and one outcome number: the correlation of 0.52 between the 1992–2002
rate and the 2018 target over the **18 development departments only** (no test department). No other outcome figure
was seen. The diagram's edges come from timing, sources and assumptions, not from the data.

## 1. Nodes

| Node | What it is |
|---|---|
| Geography | border and capital distance (2018 centres, D-16) |
| Identity | Maya share, Mayan-language share (2002); stands for a community composition that predates 1992 |
| Urban | urban share (2002) |
| Earlier | 1992–2002 emigration rate, **department level** (plan §3): the department's aggregate of its municipalities |
| Age, Education, Farm, Labour, Housing, Services | the 2002 theme indices (PC1, plan §4) |
| Y | 2008–2018 emigration (2018 census) |
| Income (latent) | household income, not measured by either census |
| Dept (latent) | department factors: drought, violence, labour demand abroad |

## 2. Edges (42; 24 rest on assumption, counting "timing + assumption")

Timing: every 2002 node comes before Y, and Earlier comes before the 2002 measurements it can shape. Sources checked
2026-12-08, all of which support **associations**, not single edges:
- Massey, D. S. (1990). Social structure, household strategies, and the cumulative causation of migration.
  *Population Index* 56(1): 3–26.
- Fussell, E. and Massey, D. S. (2004). The limits to cumulative causation: international migration from Mexican
  urban areas. *Demography* 41(1): 151–171 (Mexico; applied here by analogy).
- Adams, R. H. and Cuecuecha, A. (2010). Remittances, household expenditure and investment in Guatemala. *World
  Development* 38(11): 1626–1641.
- Selee, A., Argueta, L. and Hurtado Paz y Paz, J. J. (2022). *Migration from Huehuetenango in Guatemala's Western
  Highlands: Policy and Development Responses.* Migration Policy Institute and Asociación Pop No'j.
- Duke University, climate migration policy brief on Guatemala (2023), and IFPRI work on drought and rural emigration in
  Guatemala (supports the Dept node).

| # | From | To | Reason |
|---|---|---|---|
| 1 | Geography | Identity | assumption: Maya and Mayan-language shares are highest in the western and northern highlands |
| 2 | Geography | Urban | assumption: distance to the capital shapes urbanisation |
| 3 | Geography | Earlier | assumption: border and capital distance shape 1992-2002 emigration routes |
| 4 | Geography | Farm | assumption: terrain and distance shape the farm share of jobs |
| 5 | Geography | Y | assumption: route length to the border |
| 6 | Identity | Education | assumption: schooling gaps by language and ethnicity |
| 7 | Identity | Farm | assumption |
| 8 | Identity | Earlier | assumption: Identity stands for a stable community composition that predates 1992 |
| 9 | Identity | Y | literature (association): Indigenous highland areas send many migrants (MPI 2022, Huehuetenango) |
| 10 | Urban | Services | design: piped water and electricity are mostly urban networks |
| 11 | Urban | Housing | assumption |
| 12 | Urban | Education | assumption: school supply |
| 13 | Urban | Farm | design: rural areas hold farm work |
| 14 | Urban | Labour | assumption |
| 15 | Urban | Y | literature (association): rural areas send more (Duke brief 2023); networks weaker in cities (Fussell & Massey 2004, Mexico) |
| 16 | Earlier | Housing | timing + literature: remittance households spend more on housing (Adams & Cuecuecha 2010) |
| 17 | Earlier | Services | timing + assumption: remittances pay for connections |
| 18 | Earlier | Age | timing + design: those who left are missing from the 2002 age and household structure |
| 19 | Earlier | Y | literature: migrant networks lower later costs (Massey 1990, cumulative causation) |
| 20 | Earlier | Education | timing + literature: and on education (Adams & Cuecuecha 2010) |
| 21 | Identity | Housing | assumption: unequal public and private investment by community |
| 22 | Identity | Services | assumption: unequal public investment by community |
| 23 | Urban | Age | assumption: urban households are smaller |
| 24 | Education | Labour | assumption |
| 25 | Education | Y | assumption |
| 26 | Farm | Labour | design: unpaid family work and activity rates overlap |
| 27 | Farm | Housing | assumption: farm income and house materials |
| 28 | Farm | Y | literature (association): limited land and farm income (MPI 2022) |
| 29 | Labour | Y | assumption: lack of work pushes people out |
| 30 | Age | Y | design: more people of working age, more who can leave |
| 31 | Housing | Y | literature (association): chronic poverty (MPI 2022); direction unclear (means to pay vs need) |
| 32 | Services | Y | assumption |
| 33 | Earlier | Urban | timing + assumption: emigration from rural areas lowers the rural share |
| 34 | Earlier | Farm | timing + assumption: remittances and absence reduce farm work |
| 35 | Earlier | Labour | timing + assumption: remittances and absence change activity |
| 36 | Identity | Age | assumption: fertility and household size differ by community |
| 37 | Income | Housing | latent: household income (not measured) |
| 38 | Income | Services | latent |
| 39 | Income | Education | latent |
| 40 | Income | Y | latent |
| 41 | Dept | Earlier | latent: department factors (drought, violence, labour demand abroad) |
| 42 | Dept | Y | latent |

dagitty syntax (paste into dagitty.net):

```
dag {
  Y [outcome]
  Income [latent]
  Dept [latent]
  Geography -> Identity
  Geography -> Urban
  Geography -> Earlier
  Geography -> Farm
  Geography -> Y
  Identity -> Education
  Identity -> Farm
  Identity -> Earlier
  Identity -> Y
  Urban -> Services
  Urban -> Housing
  Urban -> Education
  Urban -> Farm
  Urban -> Labour
  Urban -> Y
  Earlier -> Housing
  Earlier -> Services
  Earlier -> Age
  Earlier -> Y
  Earlier -> Education
  Identity -> Housing
  Identity -> Services
  Urban -> Age
  Education -> Labour
  Education -> Y
  Farm -> Labour
  Farm -> Housing
  Farm -> Y
  Labour -> Y
  Age -> Y
  Housing -> Y
  Services -> Y
  Earlier -> Urban
  Earlier -> Farm
  Earlier -> Labour
  Identity -> Age
  Income -> Housing
  Income -> Services
  Income -> Education
  Income -> Y
  Dept -> Earlier
  Dept -> Y
}
```

## 3. One model per theme (plan §5 step 0)

Each theme gets its own binomial multilevel model (plan §5 step 4: logit link, household counts, department random
intercept, municipality random effect for overdispersion) with only its adjustment set: its measured parents.
**Earlier is in every model** (plan §2 guard): it is a parent of 8 themes, and for Geography and Identity, where it is
a descendant, a second "direct" estimate with Earlier added is reported beside the total. Theme indices for these
models come from the single PCA fit on the development departments (plan §4); per-fold fits are for prediction only.

| Theme | Adjust for (measured parents) | Identified under the diagram? | Report as |
|---|---|---|---|
| Geography | nothing | yes | total effect |
| Identity | Geography | yes | total effect |
| Urban | Earlier, Geography | yes | total effect |
| Earlier | Geography, Identity | no: department factors confound it | adjusted association (not an effect) |
| Age | Earlier, Identity, Urban | yes | total effect |
| Education | Earlier, Identity, Urban | no: unmeasured income | adjusted association (not an effect) |
| Farm | Earlier, Geography, Identity, Urban | yes | total effect |
| Labour | Earlier, Education, Farm, Urban | yes | total effect |
| Housing | Earlier, Farm, Identity, Urban | no: unmeasured income | adjusted association (not an effect) |
| Services | Earlier, Identity, Urban | no: unmeasured income | adjusted association (not an effect) |

**What this means.** Under this diagram, 6 of 10 themes have a measured adjustment set and are read as total effects.
Earlier, Education, Housing and Services do not: income or department factors open a back-door path no measured
variable closes. Their coefficients are written "goes with, after adjusting for …", never "causes". The department
random intercept adjusts for Dept only if Dept is unrelated to the themes, which is implausible for Earlier; the
**Mundlak option** (add department means of each municipal theme) is open for Hugo (§6).

Earlier's path through Housing (Earlier → Housing → Y) belongs to **Earlier's** total, not Housing's: Housing's model
adjusts for Earlier.

## 4. Checks of the diagram that never read the outcome

The diagram implies these 14 independences among measured 2002 nodes (d-separation with the latent nodes in
place; none involves Y). Test: partial correlation on the development municipalities, department-cluster bootstrap
(2,000 resamples), alpha 0.05, Holm across all checks; the unadjusted failures are reported too, because Holm makes
a failure harder to see, which favours keeping the diagram.

**Power rule (made exact):** for each check, effective n = 266 / (1 + (m − 1) × ICC), with m the mean municipalities
per development department (266 / 18 = 14.8) and ICC the department intra-class correlation of the residualised
pair, estimated on the development data (no outcome). Power at a partial correlation of 0.3 uses the Fisher z with
effective n minus the size of the conditioning set; below 0.8, the check is "uninformative".

| # | Independence | Given |
|---|---|---|
| 1 | Geography ⟂ Age | Earlier, Identity, Urban |
| 2 | Geography ⟂ Education | Earlier, Identity, Urban |
| 3 | Geography ⟂ Labour | Earlier, Education, Farm, Urban |
| 4 | Geography ⟂ Housing | Earlier, Farm, Identity, Urban |
| 5 | Geography ⟂ Services | Earlier, Identity, Urban |
| 6 | Identity ⟂ Urban | Earlier, Geography |
| 7 | Identity ⟂ Labour | Earlier, Education, Farm, Urban |
| 8 | Farm ⟂ Age | Earlier, Identity, Urban |
| 9 | Farm ⟂ Education | Earlier, Identity, Urban |
| 10 | Farm ⟂ Services | Earlier, Identity, Urban |
| 11 | Age ⟂ Education | Earlier, Identity, Urban |
| 12 | Age ⟂ Labour | Earlier, Education, Farm, Urban |
| 13 | Age ⟂ Housing | Earlier, Farm, Identity, Urban |
| 14 | Age ⟂ Services | Earlier, Identity, Urban |

## 5. Values to fix in the pre-registration (proposed)

| Item | Proposed value |
|---|---|
| Spatial graph | Delaunay neighbours of the centres (D-20), **edges over 100 km dropped** (11), and rebuilt within each fold's municipalities (checked: the capped graph is connected on all 266 development municipalities and in each of the 18 leave-one-department-out folds); sensitivity: k = 5 nearest |
| Moran's I | on the primary model's posterior-mean (or fitted) municipality random effects, 999 permutations |
| Gradient boosting (d) | binomial loss on household counts; depth 2 to 3; learning rate 0.05; up to 2,000 trees, early stopping with patience 50 on an inner leave-one-department-out split; at least 20 municipalities per leaf |
| GP (e) | Gamma(2, 1) on each length scale (standardised inputs); signal variance Gamma(2, 2); white-noise variance Gamma(2, 4) |
| Seeds | one master seed 20261208; separate streams per use derived with `numpy.random.SeedSequence(20261208).spawn` |
| Stability | 200 distinct subsets (drawn without repeats) of the 816 ways to drop 3 of the 18 development departments |

## 6. Open for Hugo

1. The 4 unidentified themes: accept "adjusted association" labels (recommended), or add the Mundlak terms.
2. The 24 assumption edges: approve or change.
3. Approve the values in §5.

## 7. What the cold review changed (v1 → v2)

| # | Finding | Change |
|---|---|---|
| 1 | Power rule applied as "n = 18" to every check conditioning on Earlier | exact effective-n rule; every check computed |
| 2 | Earlier left out of 5 models (plan §2) | edges Earlier → Urban, Farm, Labour; direct estimate for Geography, Identity |
| 3 | Income and department factors not drawn | latent nodes; identification computed; 4 themes relabelled |
| 4 | Mediation sentence backwards | rewritten (§3) |
| 5 | Identity → Age missing | added |
| 6 | Identity → Earlier against timing | Identity defined as a stable composition |
| 7 | Drawn after the audit, not disclosed | disclosure at the top |
| 8 | Overdispersion effect and PCA source missing | stated (§3) |
| 9–13 | assumption count, sources, roles, §5 values, Holm | fixed |
