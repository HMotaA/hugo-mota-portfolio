/** Chapter 6's three SVG charts. Each mark has a shape and a direct label, so identity never rests on colour; each has
 * a hover title; the tables beside them carry the same numbers. */
import type { EvidenceDoc } from "../data/schema-types";
import { MARK, markPath, pct, SYSTEM_ORDER, systemName, WORDS, xAt } from "./trustView";

const W = 640;
const LEFT = 200;
const PLOT = W - LEFT - 56;
const TICKS = [0, 0.2, 0.4, 0.6, 0.8, 1];

function Axis({ y, top }: { y: number; top: number }) {
  return (
    <g className="axis" aria-hidden="true">
      {TICKS.map((t) => (
        <g key={t}>
          <line x1={xAt(t, LEFT, PLOT)} x2={xAt(t, LEFT, PLOT)} y1={top} y2={y} />
          <text x={xAt(t, LEFT, PLOT)} y={y + 16} textAnchor="middle">
            {pct(t)}
          </text>
        </g>
      ))}
    </g>
  );
}

/** Each real-data system's predicted share of yeses on 2010, its 95% range, the real share and the ±10-point band. */
export function LevelChart({ e8 }: { e8: EvidenceDoc["e8"] }) {
  const rowH = 44;
  const top = 34;
  const bottom = top + rowH * SYSTEM_ORDER.length;
  const obs = xAt(e8.observed, LEFT, PLOT);
  return (
    <svg className="chart level" viewBox={`0 0 ${W} ${bottom + 28}`} role="img" aria-label={WORDS.chart_title}>
      <rect className="band" x={xAt(e8.observed - 0.1, LEFT, PLOT)} y={top - 8} width={xAt(0.2, 0, PLOT)} height={bottom - top + 8}>
        <title>{WORDS.band}</title>
      </rect>
      <Axis y={bottom} top={top - 8} />
      <line className="observed" x1={obs} x2={obs} y1={top - 14} y2={bottom} />
      <text className="observedlabel" x={obs} y={top - 18} textAnchor="middle">
        {WORDS.observed}: {pct(e8.observed)}
      </text>
      {SYSTEM_ORDER.map((id, i) => {
        const s = e8.systems.find((x) => x.id === id);
        if (!s) return null;
        const y = top + rowH * i + rowH / 2;
        const [lo, hi] = s.gap_95;
        return (
          <g key={id} className="row">
            <text className="name" x={LEFT - 12} y={y + 4} textAnchor="end">
              {systemName(id)}
            </text>
            <line className="range" x1={xAt(e8.observed + (lo ?? 0), LEFT, PLOT)} x2={xAt(e8.observed + (hi ?? 0), LEFT, PLOT)} y1={y} y2={y} />
            <path d={markPath(MARK[id].shape, xAt(s.predicted, LEFT, PLOT), y, 6)} style={{ fill: MARK[id].color }}>
              <title>{`${systemName(id)}: ${pct(s.predicted)} predicted (${s.level_label})`}</title>
            </path>
            <text className="value" x={W - 8} y={y + 4} textAnchor="end">
              {pct(s.predicted)}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

/** Type by type: each scored type's real 2010 rate (its colour, a tick) against the three systems' predictions. */
export function PerTypeChart({ e8, names }: { e8: EvidenceDoc["e8"]; names: Record<number, string> }) {
  const rowH = 30;
  const top = 12;
  const bottom = top + rowH * e8.types_scored.length;
  return (
    <svg className="chart pertype" viewBox={`0 0 ${W} ${bottom + 28}`} role="img" aria-label={WORDS.per_type_title}>
      <Axis y={bottom} top={top} />
      {e8.types_scored.map((t, i) => {
        const y = top + rowH * i + rowH / 2;
        return (
          <g key={t.type_id} className="row">
            <text className="name" x={LEFT - 12} y={y + 4} textAnchor="end">
              {names[t.type_id] ?? `Type ${t.type_id}`} ({t.n})
            </text>
            <line className="real" x1={xAt(t.observed, LEFT, PLOT)} x2={xAt(t.observed, LEFT, PLOT)} y1={y - 10} y2={y + 10}
              style={{ stroke: `var(--type-${t.type_id})` }}>
              <title>{`${names[t.type_id] ?? `Type ${t.type_id}`}: ${pct(t.observed)} really said yes`}</title>
            </line>
            {SYSTEM_ORDER.map((id) => {
              const p = e8.systems.find((s) => s.id === id)?.per_type.find((x) => x.type_id === t.type_id)?.predicted;
              return p === undefined ? null : (
                <path key={id} d={markPath(MARK[id].shape, xAt(p, LEFT, PLOT), y, 4.5)}
                  style={id === "forest" ? { fill: "none", stroke: MARK[id].color, strokeWidth: 1.5 } : { fill: MARK[id].color }}>
                  <title>{`${systemName(id)}: ${pct(p)} predicted for ${names[t.type_id] ?? `type ${t.type_id}`}`}</title>
                </path>
              );
            })}
          </g>
        );
      })}
    </svg>
  );
}

/** The key under a chart: each system's shape and name, and what the coloured tick means. */
export function SystemKey() {
  return (
    <ul className="key">
      <li>
        <svg width="14" height="16" aria-hidden="true">
          <line x1="7" x2="7" y1="1" y2="15" style={{ stroke: "var(--dust)", strokeWidth: 3 }} />
        </svg>
        Real 2010 rate (in the type's colour)
      </li>
      {SYSTEM_ORDER.map((id) => (
        <li key={id}>
          <svg width="14" height="16" aria-hidden="true">
            <path d={markPath(MARK[id].shape, 7, 8, 4.5)}
              style={id === "forest" ? { fill: "none", stroke: MARK[id].color, strokeWidth: 1.5 } : { fill: MARK[id].color }} />
          </svg>
          {systemName(id)}
        </li>
      ))}
    </ul>
  );
}

/** Predicted against real yes-rate by tenth of customers: held out while tuning, and the test block. */
export function CalibrationChart({ heldOut, testBlock }: {
  heldOut: EvidenceDoc["held_out"]["calibration"];
  testBlock: EvidenceDoc["e1"]["calibration"];
}) {
  const size = 300;
  const pad = 40;
  const max = 0.4;
  const at = (v: number) => pad + (Math.min(v, max) / max) * (size - pad - 10);
  const y = (v: number) => size - pad - (Math.min(v, max) / max) * (size - pad - 10);
  const ticks = [0, 0.1, 0.2, 0.3, 0.4];
  return (
    <svg className="chart calib" viewBox={`0 0 ${size + 150} ${size}`} role="img" aria-label={WORDS.calibration_title}>
      <g className="axis" aria-hidden="true">
        {ticks.map((t) => (
          <g key={t}>
            <line x1={at(t)} x2={at(t)} y1={y(0)} y2={y(max)} />
            <line x1={at(0)} x2={at(max)} y1={y(t)} y2={y(t)} />
            <text x={at(t)} y={y(0) + 16} textAnchor="middle">{pct(t)}</text>
            <text x={at(0) - 6} y={y(t) + 4} textAnchor="end">{pct(t)}</text>
          </g>
        ))}
      </g>
      <line className="diagonal" x1={at(0)} y1={y(0)} x2={at(max)} y2={y(max)} />
      {heldOut.map((c, i) => (
        <path key={`h${i}`} d={markPath("circle", at(c.predicted), y(c.observed), 4.5)} style={{ fill: "var(--star)" }}>
          <title>{`${WORDS.held_out}: predicted ${pct(c.predicted)}, real ${pct(c.observed)}`}</title>
        </path>
      ))}
      {testBlock.map((c, i) => (
        <path key={`t${i}`} d={markPath("triangle", at(c.predicted), y(c.observed), 5)} style={{ fill: MARK.forest_types.color }}>
          <title>{`${WORDS.test_block}: predicted ${pct(c.predicted)}, real ${pct(c.observed)}`}</title>
        </path>
      ))}
      <g className="legend">
        <path d={markPath("circle", size + 8, 40, 4.5)} style={{ fill: "var(--star)" }} />
        <text x={size + 18} y={44}>Held out</text>
        <path d={markPath("triangle", size + 8, 64, 5)} style={{ fill: MARK.forest_types.color }} />
        <text x={size + 18} y={68}>Test block</text>
        <text x={size + 2} y={96} className="note">Dashed: exact</text>
      </g>
    </svg>
  );
}
