// The manifest (M8, B-097): groups of emigrants, never people, by sex and age at leaving and by period, with the
// household-size warning under it. Every number is read from data/manifiesto.json.
import { ScrollCaption, TableScroll } from "../data/TableScroll";
import type { Manifest, ManifestGroup, SizeRow } from "../data/types";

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

/** What the table by sex cannot show: the gap between men and women is probably too wide (docs/checks/external-validation). */
export const SEX_GAP_NOTE =
  "Fewer women than men left, by an uncertain margin. Among the people households listed, other listed traits equal, women's odds of leaving in 2008–2017 were 0.23 times men's (0.17 to 0.31), and 0.25 times (0.19 to 0.34) in the average department. That gap is probably too wide: outside sources suggest roughly 0.3 to 0.7, a sensitivity range, not a confidence interval. Households that left whole may explain part of this, but probably not all. Women whom households did not list, and men whom the US survey missed, may also matter.";

const N = new Intl.NumberFormat("en-US");

/** The row label: "Men, 18 to 29 at leaving"; an age code missing from AGE_WORDS is shown as it is. */
export function groupLabel(g: ManifestGroup): string {
  return `${SEX_WORDS[g.sexo]}, ${AGE_WORDS[g.edad] ?? g.edad} at leaving`;
}

/** The sentence over the table: the largest group by its count over the declared years, and the total there. */
export function largestGroupLine(m: Manifest): string {
  const declared = (g: ManifestGroup) =>
    m.periodos.reduce((s, p, i) => (p === "no_declarado" ? s : s + (g.conteos[i] ?? 0)), 0);
  const top = m.grupos.reduce((a, b) => (declared(b) > declared(a) ? b : a));
  const total = m.grupos.reduce((s, g) => s + declared(g), 0);
  return (
    `${groupLabel(top)} are the largest group: ${N.format(declared(top))} of the ${N.format(total)} people ` +
    `who left in 2008 to 2018 and were still abroad in 2018, in the ${m.departamentos} departments shown.`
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
          People who left in 2008 to 2018 and were still abroad, plus those with no declared year, by sex and age at
          leaving ({manifest.departamentos} development departments; the 4 test departments are left out)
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
        they show lower odds. Neither count is shown to be a bound, so the study does not read household size.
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
