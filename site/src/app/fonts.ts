/** The faces a chapter's first paint uses. Loading them with the chapter's code means its text draws once, in the
 * right font, instead of jumping when the fonts swap in (B-055: layout shift 0.06–0.15 on /try once the text drew
 * early). Capped, so a slow network never holds the page back for long. */
export const FIRST_PAINT_FACES = [
  '800 1em "Epilogue"',
  '400 1em "Inter"',
  '500 1em "Inter"',
  '600 1em "Inter"',
  '500 1em "IBM Plex Mono"',
] as const;

export const FONT_WAIT_CAP_MS = 600;

/** Resolves when the faces have loaded, or after capMs, whichever comes first. Never rejects. */
export function fontsLoaded(
  fonts: Pick<FontFaceSet, "load"> | undefined = typeof document === "undefined" ? undefined : document.fonts,
  capMs: number = FONT_WAIT_CAP_MS,
): Promise<void> {
  if (!fonts) return Promise.resolve();
  const loads = Promise.all(FIRST_PAINT_FACES.map((face) => fonts.load(face))).then(
    () => undefined,
    () => undefined,
  );
  const cap = new Promise<void>((resolve) => setTimeout(resolve, capMs));
  return Promise.race([loads, cap]);
}
