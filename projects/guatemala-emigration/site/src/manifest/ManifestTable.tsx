// The manifest (M8, B-097): groups of emigrants, never people, by sex and age at leaving and by period, with the
// household-size warning under it. Every number is read from data/manifiesto.json.
import { ScrollCaption, TableScroll } from "../data/TableScroll";
import type { Manifest, ManifestGroup, SizeRow } from "../data/types";
import { REPO } from "../map/ScrollMap";

export const SEX_WORDS: Record<ManifestGroup["sexo"], string> = { hombre: "Men", mujer: "Women" };
export const AGE_WORDS: Record<string, string> = {
  "<15": "under 15",
  "15-17": "15 to 17",
  "18-29": "18 to 29",
  "30-44": "30 to 44",
  "45+": "45 and over",
};
export const PERIOD_WORDS: Record<string, string> = {
  "2008-2012": "Left 2008 to 2012",
  "2013-2018": "Left 2013 to 2018",
  no_declarado: "Year not declared",
};
export const HIDDEN = "too few to publish";

/** What the table by sex cannot show: outside sources disagree on the size of the gap between men and women (docs/checks/external-validation). */
export const SEX_GAP_NOTE =
  "Fewer women than men left, by an uncertain margin. Among people whom households listed as having left and still being abroad, women's odds were 0.23 times men's (0.17 to 0.31) in the model (2008–2018). Outside sources, which do not count the same people, give 0.10 to 0.59: a wider gap or a narrower one. We lean towards the US survey, which gives a narrower gap (0.45 or 0.59; groups chosen after the figures were read), a judgement. But in the US survey of 2018, Guatemalans aged 10–59 who had entered since 2008 and lived without a spouse, partner, parent or child give about 0.25, close to the census (exploratory, one survey year; living so may itself select men). We cannot tell whether households that left whole explain the difference. Households in the census of 2002 reported a larger share of women, 42.6% (22 departments) against 21.5% in our 2018 tables (18 departments), but its question was different (added after the results, from outside sources).";
export const SEX_GAP_SOURCE = `${REPO}/blob/main/projects/guatemala-emigration/docs/checks/external-validation/README.md`;

const N = new Intl.NumberFormat("en-US");

/** The row label: "Men, 18 to 29 at leaving"; an age code missing from AGE_WORDS is shown as it is. */
export function groupLabel(g: ManifestGroup): string {
  return `${SEX_WORDS[g.sexo]}, ${AGE_WORDS[g.edad] ?? g.edad} at leaving`;
}

/** The sentence over the table: the largest group by its count over the declared years, and the total there; a second
    one when a count in those years is hidden, since it is then missing from the total. */
export function largestGroupLine(m: Manifest): string {
  const declared = (g: ManifestGroup) =>
    m.periodos.reduce((s, p, i) => (p === "no_declarado" ? s : s + (g.conteos[i] ?? 0)), 0);
  const top = m.grupos.reduce((a, b) => (declared(b) > declared(a) ? b : a));
  const total = m.grupos.reduce((s, g) => s + declared(g), 0);
  const hidden = m.grupos.some((g) => m.periodos.some((p, i) => p !== "no_declarado" && (g.conteos[i] ?? null) === null));
  return (
    `${groupLabel(top)} are the largest group: ${N.format(declared(top))} of the ${N.format(total)} people ` +
    `whom households listed as having left in 2008 to 2018 and still being abroad in 2018, in the ${m.departamentos} departments shown.` +
    (hidden ? " Counts that are too few to publish are left out, so the total is too low." : "")
  );
}

/** An odds ratio with its interval: [7.34, 7.11, 7.59] gives "7.34 (7.11 to 7.59)". */
export function formatRatio(v: number[]): string {
  return `${v[0] ?? ""} (${v[1] ?? ""} to ${v[2] ?? ""})`;
}

/** The size band as words: "3-4" gives "3 to 4 members", "7+" gives "7 or more members". */
export function bandWords(banda: string): string {
  return banda.endsWith("+") ? `${banda.slice(0, -1)} or more members` : `${banda.replace("-", " to ")} members`;
}

/** The manifest table: one row per group, one column per period, a hidden count in words. */
export function ManifestTable({ manifest }: { manifest: Manifest }) {
  return (
    <TableScroll labelledBy="manifest-caption">
      <table className="manifest">
        <ScrollCaption id="manifest-caption">
          People whom households listed as having left in 2008 to 2018 and still being abroad, plus those with no declared year, by sex and age at
          leaving ({manifest.departamentos} departments used to build the models; the 4 kept apart to test them are left out)
        </ScrollCaption>
        <thead>
          <tr>
            <th scope="col">Group</th>
            {manifest.periodos.map((p) => (
              <th scope="col" key={p}>
                {PERIOD_WORDS[p] ?? p}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {manifest.grupos.map((g) => (
            <tr key={`${g.sexo}${g.edad}`} className="manifest-row">
              <th scope="row">{groupLabel(g)}</th>
              {g.conteos.map((c, i) => (
                <td key={manifest.periodos[i] ?? i}>{c === null ? HIDDEN : N.format(c)}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </TableScroll>
  );
}

/** The household-size warning: the odds ratios with and without the add-back, side by side, and what they mean. */
export function SizeWarning({ rows }: { rows: SizeRow[] }) {
  return (
    <div className="size-warning">
      <p>
        <strong>Household size points both ways.</strong> Counted with each emigrant put back in their 2018 household,
        larger households show higher odds that someone left in 2008 to 2018; counted only by who was there in 2018,
        they show lower odds. The truth may lie outside both counts, so the study draws no conclusion from household size.
      </p>
      <TableScroll labelledBy="size-warning-caption">
        <table>
          <ScrollCaption id="size-warning-caption">
            Odds of leaving in 2008 to 2018, ages 10 to 59, against households of 1 to 2 members (95% intervals, too
            narrow: they assume the same association in every department)
          </ScrollCaption>
          <thead>
            <tr>
              <th scope="col">Household size</th>
              <th scope="col">Emigrants counted back</th>
              <th scope="col">Only who was there in 2018</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.banda}>
                <th scope="row">{bandWords(r.banda)}</th>
                <td>{formatRatio(r.con)}</td>
                <td>{formatRatio(r.sin)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </TableScroll>
    </div>
  );
}
