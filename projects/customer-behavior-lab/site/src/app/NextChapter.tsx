/** The hand-off at the end of a chapter: one line that carries the story on (from the judge's story.json), and a link
 * to the next chapter that keeps the chosen type and offer. */
import { Link } from "react-router";
import story from "../content/story.json";
import { useOffer, withOffer } from "../engine/offer";
import { chapterNumber } from "./chapters";
import { useSelectedType, withType } from "./selectedType";

const LINES: Record<string, string> = story.next;

export function NextChapter({ from }: { from: number }) {
  const [selected] = useSelectedType();
  const [offer] = useOffer();
  const line = LINES[String(from)];
  if (line === undefined) return null;
  const next = chapterNumber(from + 1);
  return (
    <nav className="nextch" aria-label="Next chapter" data-from={from}>
      <p>{line}</p>
      <Link to={`${next.path}${withOffer(withType("", selected), offer)}`}>
        Chapter {next.n}: {next.title} →
      </Link>
    </nav>
  );
}
