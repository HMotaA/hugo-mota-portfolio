/** Chapter 4's rivers chart: per channel, a track of 100 contacted, the share who opened (outlined), and the yeses
 * in two segments (after opening, solid; on a call-back, striped). A table gives the same numbers. */

import type { RiverRow } from "./rivers";
import { riverText } from "./rivers";

const pct = (v: number): string => `${v.toFixed(2)}%`;

export function RiversChart({ rows, type }: { rows: RiverRow[]; type: number }) {
  return (
    <div className="rivers tc" data-type={type}>
      <p className="river riverhead" aria-hidden="true">
        <span>Channel</span>
        <span>Out of 100 contacted</span>
        <span>Yes</span>
      </p>
      <ul className="riverlist">
        {rows.map((row) => (
          <li className="river" key={row.channel}>
            <span className="lab">{row.label}</span>
            <span className="track" role="img" aria-label={riverText(row)}>
              <span className="open" style={{ width: pct(row.opened) }} />
              <span className="yes-open" style={{ width: pct(row.yesAfterOpening) }} />
              <span className="yes-call" style={{ left: pct(row.yesAfterOpening), width: pct(row.yesByCallBack) }} />
            </span>
            <span className="rnum">{row.yes.toFixed(1)}%</span>
          </li>
        ))}
      </ul>
      <p className="legend" aria-hidden="true">
        <span><i className="key open" />Opened</span>
        <span><i className="key yes-open" />Said yes after opening</span>
        <span><i className="key yes-call" />Said yes on a call-back</span>
      </p>
      <details className="astable">
        <summary>Show as a table</summary>
        <table>
          <caption>Out of 100 contacted on each channel</caption>
          <thead>
            <tr>
              <th scope="col">Channel</th>
              <th scope="col">Opened</th>
              <th scope="col">Yes after opening</th>
              <th scope="col">Yes on a call-back</th>
              <th scope="col">Yes in all</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.channel}>
                <th scope="row">{row.label}</th>
                <td>{row.opened.toFixed(1)}</td>
                <td>{row.yesAfterOpening.toFixed(1)}</td>
                <td>{row.yesByCallBack.toFixed(1)}</td>
                <td>{row.yes.toFixed(1)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </div>
  );
}
