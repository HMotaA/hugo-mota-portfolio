/** The app root: the seven chapter routes inside the shell, and a not-found page for every other path.
 * Chapters 4, 5 and 7 load lazily, so their code (and the engine) stays out of the first load. */
import { BrowserRouter, Route, Routes } from "react-router";
import { Suspense, lazy, type ComponentType } from "react";
import { ChapterPlaceholder, NotFound } from "./app/ChapterPlaceholder";
import { CHAPTERS } from "./app/chapters";
import { Shell } from "./app/Shell";
import { MeetThem } from "./chapters/MeetThem";
import { TenKinds } from "./chapters/TenKinds";

const LAZY: Record<string, ComponentType> = {
  "/why": lazy(() => import("./chapters/Why")),
  "/try": lazy(() => import("./chapters/Try")),
  "/built": lazy(() => import("./chapters/Built")),
};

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
          const Page = LAZY[chapter.path];
          return (
            <Route
              key={chapter.n}
              path={chapter.path}
              element={
                Page ? (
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
