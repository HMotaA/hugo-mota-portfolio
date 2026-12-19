// T-803 scaffold: the page shell with an empty section list. Sections (board, scroll map, manifest, information
// desk, findings, limits and method) are added one brief at a time, in the order of docs/ui-plan.md.
export const SECTIONS: readonly { id: string; title: string }[] = [];

export function App() {
  return (
    <>
      <header>
        <h1>Guatemala emigration, 2008 to 2018</h1>
      </header>
      <main>
        <nav aria-label="Sections">
          <ol>
            {SECTIONS.map((s) => (
              <li key={s.id}>
                <a href={`#${s.id}`}>{s.title}</a>
              </li>
            ))}
          </ol>
        </nav>
      </main>
      <footer>
        <p>
          By Hugo Mota, Senior Product Manager. <a href="https://github.com/HMotaA/hugo-mota-portfolio">Portfolio</a>
        </p>
      </footer>
    </>
  );
}
