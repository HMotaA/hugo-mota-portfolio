/** The seven chapters of the story (PR-001 v4.7), in reading order. Each has its own path so a cold link works. */
export interface Chapter {
  /** 1-7, the reading order. */
  n: number;
  path: string;
  title: string;
  /** The question the chapter answers (shown on its placeholder until it is built). */
  question: string;
  /** When the chapter's content arrives; null once it is built. */
  arrives: string | null;
}

export const CHAPTERS: readonly Chapter[] = [
  { n: 1, path: "/", title: "Meet them", question: "Who are the bank's customers?", arrives: null },
  { n: 2, path: "/types", title: "Ten kinds of people", question: "Who says yes?", arrives: null },
  { n: 3, path: "/persona", title: "What the numbers can't see", question: "Why does a 30% customer still say no?", arrives: "M5" },
  { n: 4, path: "/why", title: "Why they say yes or no", question: "Where does the offer lose people?", arrives: "M4" },
  { n: 5, path: "/try", title: "Try it", question: "What would my offer do?", arrives: "M4–M5" },
  { n: 6, path: "/trust", title: "Can we trust it?", question: "Does it hold up?", arrives: "M6" },
  { n: 7, path: "/built", title: "How it's built", question: "What's real, what's synthetic?", arrives: "v0.1" },
];

/** The chapter at a pathname; a trailing slash is ignored ("/types/" is "/types"). Undefined for any other path. */
export function chapterByPath(pathname: string): Chapter | undefined {
  const path = pathname.length > 1 ? (pathname.replace(/\/+$/, "") || "/") : pathname;
  return CHAPTERS.find((chapter) => chapter.path === path);
}

/** The chapter numbered n (1-7); throws for any other number. */
export function chapterNumber(n: number): Chapter {
  const chapter = CHAPTERS.find((c) => c.n === n);
  if (!chapter) throw new Error(`No chapter ${n}`);
  return chapter;
}
