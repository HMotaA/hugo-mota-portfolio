/** Chapter 7's E6 chart (docs/plans/M7-B-site.md): one row per comparison, its 95% range, a dot at the difference and
 * the verdict as a word, over the 10-point band. Identity never rests on colour; every dot has a title with its numbers,
 * and the table beside it carries them all. */
import { fill, rows, signed, TICKS, WORDS, xAtPoints, type E6, type E6Row } from "./e6View";

const W = 640;
const LEFT = 250;
const PLOT = W - LEFT - 130;
const ROW = 30;
const TOP = 34;

export function verdictWord(row: E6Row): string {
  return row.verdict === "control" ? WORDS.verdict.control : row.verdict === "shift" ? WORDS.verdict.shift : WORDS.verdict.none;
}

/** One row per comparison: name and n, the 95% range, a dot at the difference, the verdict as a word. */
export function E6Chart({ e6 }: { e6: E6 }) {
  const list = rows(e6);
  const bottom = TOP + ROW * list.length;
  const zero = xAtPoints(0, LEFT, PLOT);
  return (
    <svg className="chart e6" viewBox={`0 0 ${W} ${bottom + 28}`} role="img" aria-label={WORDS.chart_title}>
      <rect className="band" x={xAtPoints(-e6.bar, LEFT, PLOT)} y={TOP - 8} width={xAtPoints(e6.bar, LEFT, PLOT) - xAtPoints(-e6.bar, LEFT, PLOT)} height={bottom - TOP + 8}>
        <title>{fill(WORDS.band, { bar: e6.bar })}</title>
      </rect>
      <text className="bandlabel" x={zero} y={TOP - 14} textAnchor="middle">
        {fill(WORDS.band, { bar: e6.bar })}
      </text>
      <g className="axis" aria-hidden="true">
        {TICKS.map((t) => (
          <g key={t}>
            <line x1={xAtPoints(t, LEFT, PLOT)} x2={xAtPoints(t, LEFT, PLOT)} y1={TOP - 8} y2={bottom} />
            <text x={xAtPoints(t, LEFT, PLOT)} y={bottom + 16} textAnchor="middle">
              {t === 0 ? "0" : signed(t).replace(".0", "")}
            </text>
          </g>
        ))}
      </g>
      <line className="zero" x1={zero} x2={zero} y1={TOP - 8} y2={bottom} />
      {list.map((row, i) => {
        const y = TOP + ROW * i + ROW / 2;
        return (
          <g key={row.key} className={`row ${row.verdict}`}>
            <text className="name" x={LEFT - 12} y={y + 4} textAnchor="end">
              {row.name} (n={row.n})
            </text>
            <line className="range" x1={xAtPoints(row.lo, LEFT, PLOT)} x2={xAtPoints(row.hi, LEFT, PLOT)} y1={y} y2={y} />
            <circle className="dot" cx={xAtPoints(row.difference, LEFT, PLOT)} cy={y} r={5}>
              <title>{`${row.name}: ${signed(row.difference)} points, 95% range ${signed(row.lo)} to ${signed(row.hi)}, ${row.n} customers (${verdictWord(row)})`}</title>
            </circle>
            <text className="verdict" x={W - 8} y={y + 4} textAnchor="end">
              {verdictWord(row)}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
