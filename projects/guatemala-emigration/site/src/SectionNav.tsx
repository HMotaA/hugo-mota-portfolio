// The section links, with the section being read marked (M10). On a wide, tall enough screen the row stays at the top
// (styles.css); elsewhere the pinned map needs that room, so the row stays under the title and is still marked.
import { useEffect, useState } from "react";

export type Section = { id: string; title: string };

// A section is being read once its top passes this share of the screen's height.
export const READING_LINE = 1 / 3;

/** The last section whose top is at or above `line`; the first before that, and the last at the end of the page. */
export function pickSection(tops: readonly number[], line: number, atEnd: boolean): number {
  if (atEnd) return tops.length - 1;
  return Math.max(0, tops.findLastIndex((top) => top <= line));
}

/** The id of the section being read: on a cold load the address's, so it is right before the page scrolls to it. */
export function useCurrentSection(sections: readonly Section[]): string | undefined {
  const [current, setCurrent] = useState(() => {
    const named = window.location.hash.slice(1);
    return (sections.find((s) => s.id === named) ?? sections[0])?.id;
  });
  useEffect(() => {
    let frame = 0;
    const read = () => {
      frame = 0;
      const tops = sections.map((s) => document.getElementById(s.id)?.getBoundingClientRect().top ?? Infinity);
      const left = document.documentElement.scrollHeight - window.innerHeight - window.scrollY;
      setCurrent(sections[pickSection(tops, window.innerHeight * READING_LINE, window.scrollY > 0 && left <= 1)]?.id);
    };
    // At most one reading per frame, and none while nothing scrolls.
    const onScroll = () => {
      if (frame === 0) frame = requestAnimationFrame(read);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
      cancelAnimationFrame(frame);
    };
  }, [sections]);
  return current;
}

/** One link per section; the footer trail holds the page's own mark, so this one is a place in the page. */
export function SectionNav({ sections }: { sections: readonly Section[] }) {
  const current = useCurrentSection(sections);
  return (
    <nav className="section-nav" aria-label="Sections">
      <ol>
        {sections.map((s) => (
          <li key={s.id}>
            <a href={`#${s.id}`} aria-current={s.id === current ? "location" : undefined}>
              <span>{s.title}</span>
            </a>
          </li>
        ))}
      </ol>
    </nav>
  );
}
