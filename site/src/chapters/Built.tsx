/** Chapter 7, "How it's built": loaded lazily, so its code stays out of the first load. A placeholder until B-043. */
import { ChapterPlaceholder } from "../app/ChapterPlaceholder";
import { chapterNumber } from "../app/chapters";

export default function Built() {
  return <ChapterPlaceholder chapter={chapterNumber(7)} />;
}
