/** Chapter 4, "Why they say yes or no": loaded lazily, so its code stays out of the first load. A placeholder until B-042. */
import { ChapterPlaceholder } from "../app/ChapterPlaceholder";
import { chapterNumber } from "../app/chapters";

export default function Why() {
  return <ChapterPlaceholder chapter={chapterNumber(4)} />;
}
