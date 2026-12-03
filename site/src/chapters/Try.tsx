/** Chapter 5, "Try it": loaded lazily, so its code stays out of the first load. A placeholder until B-042. */
import { ChapterPlaceholder } from "../app/ChapterPlaceholder";
import { chapterNumber } from "../app/chapters";

export default function Try() {
  return <ChapterPlaceholder chapter={chapterNumber(5)} />;
}
