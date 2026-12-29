/** The seven chapters of the story (PR-001 v4.7), in reading order. Each has its own path so a cold link works. Each
 * chapter's name is one question (approved by the owner, 2026-12-19): the same string in the chapter bar, the eyebrow,
 * the hand-off links and the page title. */
export interface Chapter {
  /** 1-7, the reading order. */
  n: number;
  path: string;
  /** The chapter's name: the question it answers. */
  title: string;
  /** When the chapter's content arrives; null once it is built. */
  arrives: string | null;
}

export const CHAPTERS: readonly Chapter[] = [
  { n: 1, path: "/", title: "Who are the customers?", arrives: null },
  { n: 2, path: "/types", title: "Who says yes?", arrives: null },
  { n: 3, path: "/persona", title: "Why do they say no? AI personas answer", arrives: null },
  { n: 4, path: "/why", title: "Which channel reaches them?", arrives: null },
  { n: 5, path: "/try", title: "What would my offer do?", arrives: null },
  { n: 6, path: "/trust", title: "Did the algorithm hold up a year later?", arrives: null },
  { n: 7, path: "/built", title: "What's real, what's synthetic?", arrives: null },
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
