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

/** The table's caption, which stays in view while a wide table scrolls under it. */
export function ScrollCaption({ id, children }: { id: string; children: ReactNode }) {
  return (
    <caption id={id}>
      <span className="scroll-caption">{children}</span>
    </caption>
  );
}
