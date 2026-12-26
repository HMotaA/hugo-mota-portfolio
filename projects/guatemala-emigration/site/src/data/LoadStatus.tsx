// What a retry owes a reader who cannot see it (M9): focus on the section heading, since the pressed button goes away,
// and a spoken line once the data is there.
import { type RefObject, useCallback, useRef } from "react";
import type { FileState } from "./useJsonFile";

export const MISSING = "The data for this section is missing from this build";

/** The heading to focus and the Retry handler that focuses it, before the button that had focus is removed. */
export function useRetryFocus(retry: () => void): { heading: RefObject<HTMLHeadingElement | null>; onRetry: () => void } {
  const heading = useRef<HTMLHeadingElement>(null);
  const onRetry = useCallback(() => {
    heading.current?.focus();
    retry();
  }, [retry]);
  return { heading, onRetry };
}

interface Props {
  status: FileState<unknown>["status"];
  retried: boolean;
  what: string;
}

/** The line to announce: nothing on a first load, while loading, or on an error, which its own alert announces. */
function announcement({ status, retried, what }: Props): string {
  if (!retried) return "";
  if (status === "ready") return `${what} loaded`;
  return status === "empty" ? MISSING : "";
}

/** Always in the page, because screen readers announce only a change inside a live region they already know. */
export function LoadStatus(props: Props) {
  return (
    <p role="status" className="visually-hidden">
      {announcement(props)}
    </p>
  );
}
