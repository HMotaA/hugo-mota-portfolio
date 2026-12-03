/** The app root: the seven chapter routes inside the shell, and a not-found page for every other path.
 * Chapters 3 to 7 load lazily, so their code (and the engine) stays out of the first load. */
import { BrowserRouter, Route, Routes } from "react-router";
import { Suspense, lazy, type ComponentType } from "react";
import { ChapterPlaceholder, NotFound } from "./app/ChapterPlaceholder";
import { CHAPTERS } from "./app/chapters";
import { Shell } from "./app/Shell";
import { MeetThem } from "./chapters/MeetThem";
import { TenKinds } from "./chapters/TenKinds";

type ChapterModule = { default: ComponentType };

/** The lazy chapters' code, by path. */
export const CHAPTER_CODE: Record<string, () => Promise<ChapterModule>> = {
  "/persona": () => import("./chapters/Persona"),
  "/why": () => import("./chapters/Why"),
  "/try": () => import("./chapters/Try"),
  "/trust": () => import("./chapters/Trust"),
  "/built": () => import("./chapters/Built"),
};

const LAZY: Record<string, ComponentType> = Object.fromEntries(
  Object.entries(CHAPTER_CODE).map(([path, load]) => [path, lazy(load)]),
);

/** Chapters whose code was loaded before the first render: shown without Suspense, so React's fallback throttle
 * (about 300 ms) never delays the page a reader opened directly. */
const READY: Record<string, ComponentType> = {};

/** The path without a trailing slash ("/try/" is "/try"; "/" stays "/"). */
export function routePath(pathname: string): string {
  return pathname.length > 1 ? pathname.replace(/\/+$/, "") : pathname;
}

/** Loads the chapter code for pathname, if it is a lazy chapter, so the first render can show it directly. Never
 * throws: on failure the chapter falls back to loading lazily. */
export async function preloadChapter(pathname: string): Promise<void> {
  const path = routePath(pathname);
  const load = CHAPTER_CODE[path];
  if (!load) return;
  try {
    READY[path] = (await load()).default;
  } catch {
    // The lazy route retries and shows its own error.
  }
}

/** Shown while a lazy chapter's code loads. */
export function ChapterLoading() {
  return (
    <section className="ch">
      <div className="wrap">
        <p className="chip" role="status">
          Loading the chapter…
        </p>
      </div>
    </section>
  );
}

export function AppRoutes() {
  return (
    <Routes>
      <Route element={<Shell />}>
        <Route path="/" element={<MeetThem />} />
        <Route path="/types" element={<TenKinds />} />
        {CHAPTERS.filter((chapter) => chapter.n > 2).map((chapter) => {
          const Ready = READY[chapter.path];
          const Page = LAZY[chapter.path];
          return (
            <Route
              key={chapter.n}
              path={chapter.path}
              element={
                Ready ? (
                  <Ready />
                ) : Page ? (
                  <Suspense fallback={<ChapterLoading />}>
                    <Page />
                  </Suspense>
                ) : (
                  <ChapterPlaceholder chapter={chapter} />
                )
              }
            />
          );
        })}
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}

export function App() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  );
}
