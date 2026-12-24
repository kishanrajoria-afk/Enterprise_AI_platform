import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "../components/AIPlatformInteractiveUI.jsx";

const authMocks = vi.hoisted(() => ({
  me: vi.fn(),
  tenants: vi.fn(),
  login: vi.fn(),
  register: vi.fn(),
  loginMfa: vi.fn(),
  entraMfa: vi.fn(),
  logout: vi.fn(),
  switchTenant: vi.fn(),
}));

const projectMocks = vi.hoisted(() => ({
  create: vi.fn(),
}));

vi.mock("../api/client.js", () => ({
  authApi: {
    ...authMocks,
    entraLoginUrl: "/api/v1/auth/entra/login",
  },
}));

vi.mock("../api/queries.js", () => ({
  useProjects: () => ({ data: [] }),
  useDomain: () => ({ data: [] }),
  useCreateProject: () => ({
    mutateAsync: projectMocks.create,
    isPending: false,
  }),
  useCreateDomainItem: () => ({ mutateAsync: vi.fn() }),
}));

function renderApp() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <App />
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  authMocks.me.mockRejectedValue(new Error("Unauthorized"));
  authMocks.tenants.mockResolvedValue([]);
  projectMocks.create.mockResolvedValue({ id: "sample-project" });
});

afterEach(() => {
  vi.clearAllMocks();
});

describe("authentication screen", () => {
  it("switches from sign-in to account registration", async () => {
    renderApp();

    expect(await screen.findByRole("button", { name: "Sign in" })).toBeTruthy();
    fireEvent.click(
      screen.getByRole("button", { name: "Need an account? Register" }),
    );

    expect(screen.getByLabelText("Name")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Create account" })).toBeTruthy();
  });

  it("shows API login errors to the user", async () => {
    authMocks.login.mockRejectedValue(new Error("Invalid credentials"));
    renderApp();

    await screen.findByRole("button", { name: "Sign in" });
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "person@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "wrong-password" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() => {
      expect(screen.getByRole("alert").textContent).toContain(
        "Invalid credentials",
      );
    });
  });

  describe("authenticated workspace navigation", () => {
    beforeEach(() => {
      authMocks.me.mockResolvedValue({
        name: "Workspace User",
        email: "person@example.com",
        active_tenant_id: "tenant-1",
      });
    });

    it("promotes dashboard actions and identifies telemetry as demo data", async () => {
      renderApp();

      await screen.findByRole("heading", { name: "Welcome back," });
      expect(
        screen.getByRole("button", { name: "Create project" }),
      ).toBeTruthy();
      expect(
        screen.getByRole("button", { name: "Create workflow" }),
      ).toBeTruthy();
      expect(
        screen.getByText("Demo data · not connected to live telemetry"),
      ).toBeTruthy();
      expect(screen.getByText("No notifications yet")).toBeTruthy();
      expect(
        screen.getByText("New alerts and activity will appear here."),
      ).toBeTruthy();
      expect(
        screen.queryByText("All platform systems are operating normally."),
      ).toBeNull();

      fireEvent.click(screen.getByRole("button", { name: "Warn" }));
      expect(screen.getByText("No warning notifications yet")).toBeTruthy();

      fireEvent.click(screen.getByRole("button", { name: "Create project" }));
      expect(screen.getByRole("heading", { name: "New Project" })).toBeTruthy();
    });

    it("opens workflow creation from the dashboard action", async () => {
      renderApp();

      await screen.findByRole("button", { name: "Create workflow" });
      fireEvent.click(screen.getByRole("button", { name: "Create workflow" }));

      expect(
        await screen.findByPlaceholderText(
          "e.g., plant_quality_deviation_triage",
        ),
      ).toBeTruthy();
    });

    it("offers a sample project when the workspace has none", async () => {
      renderApp();

      expect(
        await screen.findByRole("heading", {
          name: "Create your first project",
        }),
      ).toBeTruthy();
      expect(
        screen.getByText(
          "Projects help organize your workflows, agents, and other resources. Create one to get started, or add a sample project to explore the demo.",
        ),
      ).toBeTruthy();
      fireEvent.click(
        screen.getByRole("button", { name: "Create sample project" }),
      );

      await waitFor(() => {
        expect(projectMocks.create).toHaveBeenCalledWith({
          name: "JKAIVerse Demo Project",
          description:
            "A starter project for exploring workflows, agents, and platform features.",
          tags: ["demo"],
          accent: "blue",
        });
      });
      expect(
        await screen.findByText(
          'Created sample project "JKAIVerse Demo Project".',
        ),
      ).toBeTruthy();
    });

    it("supports mobile navigation and undoing a favorite", async () => {
      renderApp();

      const menuButton = await screen.findByRole("button", {
        name: "Open navigation",
      });
      fireEvent.click(menuButton);
      expect(menuButton.getAttribute("aria-expanded")).toBe("true");
      const primaryNavigation = screen.getByRole("navigation", {
        name: "Primary navigation",
      });
      expect(document.activeElement).toBe(
        within(primaryNavigation).getByRole("button", { name: "Homepage" }),
      );
      fireEvent.keyDown(window, { key: "Escape" });
      expect(menuButton.getAttribute("aria-expanded")).toBe("false");
      expect(document.activeElement).toBe(menuButton);
      fireEvent.click(menuButton);

      fireEvent.click(
        within(primaryNavigation).getByRole("button", { name: "Workflows" }),
      );
      expect(
        await screen.findByRole("heading", { name: "Workflows" }),
      ).toBeTruthy();
      expect(menuButton.getAttribute("aria-expanded")).toBe("false");

      const addFavorite = screen.getByRole("button", {
        name: "Add Workflows to favorites",
      });
      fireEvent.click(addFavorite);
      expect(screen.getByText("Added Workflows to favorites.")).toBeTruthy();
      fireEvent.click(screen.getByRole("button", { name: "Undo" }));
      expect(
        screen
          .getByRole("button", { name: "Add Workflows to favorites" })
          .getAttribute("aria-pressed"),
      ).toBe("false");
    });

    it("confirms before signing out", async () => {
      renderApp();

      await screen.findByRole("button", { name: "Open navigation" });
      fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
      expect(
        screen.getByRole("alertdialog", { name: "Sign out?" }),
      ).toBeTruthy();
      fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
      expect(screen.queryByRole("alertdialog")).toBeNull();
      expect(authMocks.logout).not.toHaveBeenCalled();
    });
  });
});
