/** What a chapter shows until its content is built (the story it will tell, from the judge's story.json, and the
 * hand-off to the next chapter), and the page for any unknown path. */
import { Link } from "react-router";
import story from "../content/story.json";
import type { Chapter } from "./chapters";
import { NextChapter } from "./NextChapter";

const TEASERS: Record<string, string[]> = story.placeholders;

export function ChapterPlaceholder({ chapter }: { chapter: Chapter }) {
  const teaser = TEASERS[String(chapter.n)] ?? [];
  return (
    <section className="ch" aria-labelledby={`chapter-${chapter.n}`}>
      <div className="wrap">
        <p className="eyebrow">
          {chapter.n} · <span className="q">{chapter.question}</span>
        </p>
        <h1 id={`chapter-${chapter.n}`}>{chapter.title}</h1>
        {teaser.map((text) => (
          <p key={text} className="teaser">
            {text}
          </p>
        ))}
        <p className="chip">{story.coming}</p>
        <NextChapter from={chapter.n} />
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
