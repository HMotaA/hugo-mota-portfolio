/** What a chapter shows until its content is built, and the page for any unknown path. */
import { Link } from "react-router";
import type { Chapter } from "./chapters";

export function ChapterPlaceholder({ chapter }: { chapter: Chapter }) {
  return (
    <section className="ch" aria-labelledby={`chapter-${chapter.n}`}>
      <div className="wrap">
        <p className="eyebrow">Chapter {chapter.n} of 7</p>
        <h1 id={`chapter-${chapter.n}`}>{chapter.title}</h1>
        <p className="lede">{chapter.question}</p>
        <p className="chip">Coming in {chapter.arrives ?? "M3"}</p>
      </div>
    </section>
  );
}

export function NotFound() {
  return (
    <section className="ch" aria-labelledby="not-found">
      <div className="wrap">
        <h1 id="not-found">Page not found</h1>
        <p className="lede">
          This page isn't part of the story. <Link to="/">Start at chapter 1</Link>.
        </p>
      </div>
    </section>
  );
}
