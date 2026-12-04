/** The frame around every chapter: skip link, chapter bar (the chosen type travels with every link), main landmark. */
import { useEffect } from "react";
import { NavLink, Outlet, useLocation } from "react-router";
import { CHAPTERS, chapterByPath } from "./chapters";
import { FpsMeter } from "./FpsMeter";
import { useSelectedType, withType } from "./selectedType";

export const SITE_NAME = "Customer Behavior Lab";

/** "<chapter title> · Customer Behavior Lab", or "Page not found · ..." off the seven paths. */
export function pageTitle(pathname: string): string {
  return `${chapterByPath(pathname)?.title ?? "Page not found"} · ${SITE_NAME}`;
}

export function Shell() {
  const { pathname } = useLocation();
  const [selected] = useSelectedType();

  useEffect(() => {
    document.title = pageTitle(pathname);
  }, [pathname]);

  return (
    <>
      <a className="skip" href="#main">Skip to content</a>
      <nav className="chapters" aria-label="Chapters">
        <div className="wrap">
          <span className="brand">{SITE_NAME}</span>
          {CHAPTERS.map((chapter) => (
            <NavLink key={chapter.n} to={{ pathname: chapter.path, search: withType("", selected) }} end>
              <b>{chapter.n}</b>{chapter.title}
            </NavLink>
          ))}
        </div>
      </nav>
      <main id="main" tabIndex={-1}>
        <Outlet />
      </main>
      <FpsMeter />
    </>
  );
}
