import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";
import { App } from "../src/App";

afterEach(cleanup);

test("the app renders its title inside the main landmark", () => {
  render(<App />);
  const main = screen.getByRole("main");
  expect(main.id).toBe("main");
  expect(screen.getByRole("heading", { level: 1, name: "Customer Behavior Lab" })).toBeTruthy();
});
