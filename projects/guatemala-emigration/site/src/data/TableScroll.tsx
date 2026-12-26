// The box a wide table scrolls in (M9), so larger text spacing never makes the whole page scroll sideways.
import type { ReactNode } from "react";

/** A region named by the table's caption; focusable, because a keyboard can only scroll what it can focus. */
export function TableScroll({ labelledBy, children }: { labelledBy: string; children: ReactNode }) {
  return (
    <div className="table-scroll" role="region" aria-labelledby={labelledBy} tabIndex={0}>
      {children}
    </div>
  );
}
