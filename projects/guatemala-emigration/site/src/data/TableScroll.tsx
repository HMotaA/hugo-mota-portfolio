// The box a wide table scrolls in (M9), so larger text spacing never makes the whole page scroll sideways.
import { type ReactNode, useEffect, useRef, useState } from "react";

/** A region named by the table's caption; a Tab stop only while it scrolls, since a keyboard scrolls what has focus. */
export function TableScroll({ labelledBy, children }: { labelledBy: string; children: ReactNode }) {
  const box = useRef<HTMLDivElement>(null);
  const [scrolls, setScrolls] = useState(false);
  useEffect(() => {
    const el = box.current;
    if (!el || typeof ResizeObserver === "undefined") return;
    // Reports once at the start, then when the box or the table in it changes size.
    const observer = new ResizeObserver(() => setScrolls(el.scrollWidth > el.clientWidth));
    observer.observe(el);
    if (el.firstElementChild) observer.observe(el.firstElementChild);
    return () => observer.disconnect();
  }, []);
  return (
    <div ref={box} className="table-scroll" role="region" aria-labelledby={labelledBy} tabIndex={scrolls ? 0 : undefined}>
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
