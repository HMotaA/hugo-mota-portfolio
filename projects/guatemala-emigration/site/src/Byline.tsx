// The byline on the first screen (M10, proposal B): who made the study and one line on its method, with a link to the
// section that says it in full. On phones only the author and the link stay, so the board starts higher. The line says
// what docs/checks/rules-audit can show, the order of commits, and no more.
export function Byline() {
  return (
    <p className="byline">
      By Hugo Mota, Senior Product Manager.{" "}
      <span className="byline-method">
        Built from the 2002 and 2018 censuses of Guatemala; the study&apos;s own audit found each rule it checked
        committed before its results, and lists the exceptions.
      </span>{" "}
      <a href="#limits">Method</a>
    </p>
  );
}
