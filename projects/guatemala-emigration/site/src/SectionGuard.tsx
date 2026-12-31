// One section that can't be drawn does not take the page with it: without this, a data file of another shape (an open
// page that loads a newer version's file) left the whole page blank (2026-12-30).
import { Component, type ReactNode } from "react";

interface Props {
  id: string;
  title: string;
  children: ReactNode;
}

/** Draws its section, or, when that throws, the section's heading and one plain sentence. */
export class SectionGuard extends Component<Props, { broken: boolean }> {
  override state = { broken: false };

  static getDerivedStateFromError() {
    return { broken: true };
  }

  override render() {
    if (!this.state.broken) return this.props.children;
    const { id, title } = this.props;
    return (
      <section id={id} aria-labelledby={`${id}-heading`} data-load="error">
        <h2 id={`${id}-heading`}>{title}</h2>
        <p role="alert">This section could not be shown. Reload the page to try again.</p>
      </section>
    );
  }
}
