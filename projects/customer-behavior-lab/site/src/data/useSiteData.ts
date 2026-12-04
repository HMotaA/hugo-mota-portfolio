/** The site data, loaded once per page visit and shared by every chapter. */
import { useEffect, useState } from "react";
import { loadSiteData, type SiteData } from "./load";

let pending: Promise<SiteData> | null = null;

/** The shared load (started on first use). resetSiteData() is for tests. */
export function siteData(): Promise<SiteData> {
  pending ??= loadSiteData();
  return pending;
}

export function resetSiteData(): void {
  pending = null;
}

export interface SiteDataState {
  data: SiteData | null;
  error: string | null;
}

/** { data, error }: both null while loading. */
export function useSiteData(): SiteDataState {
  const [state, setState] = useState<SiteDataState>({ data: null, error: null });
  useEffect(() => {
    let live = true;
    siteData().then(
      (data) => live && setState({ data, error: null }),
      (error: unknown) => live && setState({ data: null, error: error instanceof Error ? error.message : String(error) }),
    );
    return () => {
      live = false;
    };
  }, []);
  return state;
}
