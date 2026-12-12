import { render, screen } from "@testing-library/react";
import { App } from "./App";

describe("App", () => {
  it("renders the page heading and a link back to the current console", () => {
    render(<App />);
    expect(screen.getByRole("heading", { level: 1, name: "INSIDER" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /current console/i })).toHaveAttribute("href", "/");
  });
});
