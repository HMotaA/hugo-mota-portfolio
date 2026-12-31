import { Departures } from "./board/Departures";
import { LeadNumbers } from "./board/LeadNumbers";
import { Desk } from "./desk/Desk";
import { Findings } from "./findings/Findings";
import { Limits } from "./limits/Limits";
import { Manifest } from "./manifest/Manifest";
import { ScrollMap } from "./map/ScrollMap";
import { Byline } from "./Byline";
import { SectionGuard } from "./SectionGuard";
import { SectionNav } from "./SectionNav";

// The page shell. Sections (board, scroll map, manifest, information desk, findings, limits and method) are added one
// brief at a time, in the order of docs/ui-plan.md.
export const SECTIONS: readonly { id: string; title: string }[] = [
  { id: "board", title: "Departures" },
  { id: "map", title: "Where and when" },
  { id: "manifest", title: "Who left" },
  { id: "desk", title: "Ask the study" },
  { id: "findings", title: "Findings" },
  { id: "limits", title: "Limits and method" },
];

// The one sentence every section serves (docs/ui-plan.md).
export const STORYLINE =
  "Emigration is uneven across Guatemala. No model built on 2002 conditions predicted where people left in 2008 to " +
  "2018 detectably better than each department's earlier emigration, itself a weak guide.";

// The boundary file's licence asks for this credit (data/geo/LICENSES.md).
export const BOUNDARY_LICENCE = "https://creativecommons.org/licenses/by/3.0/igo/";

export function App() {
  return (
    <>
      <a className="skip-link" href="#content">
        Skip to the content
      </a>
      <header>
        <h1>Guatemala emigration, 2008 to 2018</h1>
        <LeadNumbers />
        <p className="lede">{STORYLINE}</p>
        <Byline />
      </header>
      <SectionNav sections={SECTIONS} />
      <main id="content">
        <SectionGuard id="board" title="Departures">
          <Departures base={import.meta.env.BASE_URL} />
        </SectionGuard>
        <SectionGuard id="map" title="Where and when">
          <ScrollMap base={import.meta.env.BASE_URL} />
        </SectionGuard>
        <SectionGuard id="manifest" title="Who left">
          <Manifest base={import.meta.env.BASE_URL} />
        </SectionGuard>
        <SectionGuard id="desk" title="Ask the study">
          <Desk base={import.meta.env.BASE_URL} />
        </SectionGuard>
        <SectionGuard id="findings" title="What the study found, and how sure">
          <Findings base={import.meta.env.BASE_URL} />
        </SectionGuard>
        <Limits />
      </main>
      <footer>
        <p>By Hugo Mota, Senior Product Manager.</p>
        <p>
          Sources: INE Guatemala, 2002 and 2018 censuses. Municipal boundaries: geoBoundaries (Runfola et al. 2020),
          from CONRED and OCHA, <a href={BOUNDARY_LICENCE}>CC BY 3.0 IGO</a>; dissolved to 2002 municipalities and to
          departments by this study.
        </p>
        <nav aria-label="Breadcrumb">
          <ol>
            <li>
              <a href="https://github.com/HMotaA/hugo-mota-portfolio">Portfolio</a>
            </li>
            <li>
              <a href={import.meta.env.BASE_URL} aria-current="page">
                Guatemala emigration
              </a>
            </li>
          </ol>
        </nav>
      </footer>
    </>
  );
}
