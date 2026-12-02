/** The app root: the seven chapter routes inside the shell, and a not-found page for every other path. */
import { BrowserRouter, Route, Routes } from "react-router";
import { ChapterPlaceholder, NotFound } from "./app/ChapterPlaceholder";
import { CHAPTERS } from "./app/chapters";
import { Shell } from "./app/Shell";
import { MeetThem } from "./chapters/MeetThem";
import { TenKinds } from "./chapters/TenKinds";

export function AppRoutes() {
  return (
    <Routes>
      <Route element={<Shell />}>
        <Route path="/" element={<MeetThem />} />
        <Route path="/types" element={<TenKinds />} />
        {CHAPTERS.filter((chapter) => chapter.n > 2).map((chapter) => (
          <Route key={chapter.n} path={chapter.path} element={<ChapterPlaceholder chapter={chapter} />} />
        ))}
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
