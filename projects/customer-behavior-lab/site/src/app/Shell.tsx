/** The frame around every chapter: skip link, chapter bar (the chosen type travels with every link), main landmark,
 * and a byline that names who made it. The current chapter is found with chapterByPath, so a cold link with a
 * trailing slash ("/types/", as the host serves it) still marks it, and the bar scrolls it into view. */
import { useEffect, useRef, useState } from "react";
import { Link, Outlet, useLocation } from "react-router";
import { CHAPTERS, chapterByPath } from "./chapters";
import { FpsMeter } from "./FpsMeter";
import { useSelectedType, withType } from "./selectedType";

export const SITE_NAME = "Customer Behavior Lab";
export const AUTHOR = "Hugo Mota";
export const PORTFOLIO_URL = "https://github.com/HMotaA/hugo-mota-portfolio";

/** "<chapter title> · Customer Behavior Lab", or "Page not found · ..." off the seven paths. */
export function pageTitle(pathname: string): string {
  return `${chapterByPath(pathname)?.title ?? "Page not found"} · ${SITE_NAME}`;
}

export function Shell() {
  const { pathname } = useLocation();
  const [selected] = useSelectedType();
  const current = chapterByPath(pathname);
  const currentLink = useRef<HTMLAnchorElement>(null);
  const menuButton = useRef<HTMLButtonElement>(null);
  // the list is open only on the chapter it was opened on, so following any link closes it
  const here = current?.n ?? 0;
  const [openOn, setOpenOn] = useState<number | null>(null);
  const menuOpen = openOn === here;
  const setMenuOpen = (open: boolean) => setOpenOn(open ? here : null);

  useEffect(() => {
    document.title = pageTitle(pathname);
  }, [pathname]);

  useEffect(() => {
    currentLink.current?.scrollIntoView?.({ block: "nearest", inline: "center" });
  }, [current]);

  useEffect(() => {
    if (!menuOpen) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      setOpenOn(null);
      menuButton.current?.focus();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [menuOpen]);

  return (
    <>
      <a className="skip" href="#main">Skip to content</a>
      <nav className="chapters" aria-label="Chapters">
        <div className="wrap">
          <span className="brand">{SITE_NAME}</span>
          {CHAPTERS.map((chapter) => {
            const isCurrent = current?.n === chapter.n;
            return (
              <Link
                key={chapter.n}
                ref={isCurrent ? currentLink : undefined}
                to={{ pathname: chapter.path, search: withType("", selected) }}
                aria-current={isCurrent ? "page" : undefined}
              >
                <span className="vh">{`Chapter ${chapter.n}: ${chapter.title}`}</span>
                <b aria-hidden="true">{chapter.n}</b>
                <span className="t" aria-hidden="true">{chapter.title}</span>
              </Link>
            );
          })}
          <button
            ref={menuButton}
            type="button"
            className="menu"
            aria-expanded={menuOpen}
            aria-controls="chapter-menu"
            onClick={() => setMenuOpen(!menuOpen)}
          >
            {"All "}<span className="wide">chapters</span>
          </button>
        </div>
        {menuOpen ? (
          <ol id="chapter-menu" className="chapter-menu">
            {CHAPTERS.map((chapter) => (
              <li key={chapter.n}>
                <Link
                  to={{ pathname: chapter.path, search: withType("", selected) }}
                  aria-current={current?.n === chapter.n ? "page" : undefined}
                  onClick={() => setMenuOpen(false)}
                >
                  {`${chapter.n}. ${chapter.title}`}
                </Link>
              </li>
            ))}
          </ol>
        ) : null}
      </nav>
      <main id="main" tabIndex={-1}>
        <Outlet />
      </main>
      <footer className="byline">
        <div className="wrap">
          Built by {AUTHOR}, Product Manager. <a href={PORTFOLIO_URL}>Portfolio and code</a>
        </div>
      </footer>
      <FpsMeter />
    </>
  );
}
