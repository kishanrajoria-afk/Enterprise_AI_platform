import { fireEvent, render, screen } from "@testing-library/react";
import axe from "axe-core";
import { describe, expect, it, vi } from "vitest";

import {
  Breadcrumbs,
  GlobalSearch,
  ResourceQuickAccess,
} from "../components/AppNavigation.jsx";

describe("global navigation", () => {
  it("opens with Ctrl+K and navigates to a matching route with the keyboard", () => {
    const onNavigate = vi.fn();
    render(
      <GlobalSearch
        onNavigate={onNavigate}
        onSelectProject={vi.fn()}
        projects={[]}
      />,
    );

    fireEvent.keyDown(window, { key: "k", ctrlKey: true });
    const search = screen.getByRole("combobox", {
      name: "Search platform pages and projects",
    });
    expect(search.getAttribute("placeholder")).toBe(
      "Search platform pages and projects",
    );
    fireEvent.change(search, { target: { value: "o" } });
    fireEvent.keyDown(search, { key: "ArrowDown" });
    fireEvent.keyDown(search, { key: "Enter" });

    expect(onNavigate).toHaveBeenCalledWith("notifications");
  });

  it("opens matching projects from global search", () => {
    const onSelectProject = vi.fn();
    const project = { id: "p1", name: "Production Project" };
    render(
      <GlobalSearch
        onNavigate={vi.fn()}
        onSelectProject={onSelectProject}
        projects={[project]}
      />,
    );

    const search = screen.getByRole("combobox", {
      name: "Search platform pages and projects",
    });
    fireEvent.change(search, { target: { value: "production" } });
    fireEvent.keyDown(search, { key: "Enter" });

    expect(onSelectProject).toHaveBeenCalledWith(project);
  });

  it("explains how empty favorites and recent resources are populated", () => {
    render(
      <ResourceQuickAccess
        favorites={[]}
        recent={[]}
        onNavigate={vi.fn()}
        onToggleFavorite={vi.fn()}
      />,
    );

    expect(
      screen.getByText(
        "Use the star beside a page or project to save it here.",
      ),
    ).toBeTruthy();
    expect(
      screen.getByText("Pages and projects you visit will appear here."),
    ).toBeTruthy();
  });

  it("provides an accessible breadcrumb and search experience", async () => {
    const { container } = render(
      <>
        <Breadcrumbs activeRoute="workflows" onNavigate={vi.fn()} />
        <GlobalSearch
          onNavigate={vi.fn()}
          onSelectProject={vi.fn()}
          projects={[]}
        />
      </>,
    );

    const results = await axe.run(container, {
      runOnly: {
        type: "tag",
        values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "best-practice"],
      },
      // jsdom cannot measure color contrast; the browser E2E audit covers it.
      rules: { "color-contrast": { enabled: false } },
    });
    expect(results.violations).toEqual([]);
  });
});
