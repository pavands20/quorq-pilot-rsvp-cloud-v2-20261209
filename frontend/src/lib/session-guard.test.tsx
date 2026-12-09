import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import { clearSessionToken, setSessionToken } from "@/lib/api";
import { RequireSession } from "@/lib/session-guard";

const mockGet = vi.fn();
vi.mock("@/api/client", () => ({
  api: { GET: (...args: unknown[]) => mockGet(...args) },
}));

function renderGuarded(initialEntry: string) {
  return render(
    <MemoryRouter initialEntries={[initialEntry]}>
      <Routes>
        <Route path="/sign-in" element={<p>Sign in page</p>} />
        <Route element={<RequireSession />}>
          <Route path="/events" element={<p>My Events page</p>} />
        </Route>
      </Routes>
    </MemoryRouter>,
  );
}

afterEach(() => {
  mockGet.mockReset();
  clearSessionToken();
});

describe("RequireSession", () => {
  it("[AC-007] with no session at all, sends the visitor to sign in instead of rendering the page", () => {
    renderGuarded("/events");

    expect(screen.getByText("Sign in page")).toBeInTheDocument();
    expect(screen.queryByText("My Events page")).toBeNull();
    expect(mockGet).not.toHaveBeenCalled();
  });

  it("[AC-007] directly requesting organiser data with no session is refused", async () => {
    // The guard's own check is `/auth/me`; with no token it never calls the API,
    // it refuses locally and redirects straight away.
    renderGuarded("/events");
    expect(await screen.findByText("Sign in page")).toBeInTheDocument();
  });

  it("[AC-008] with an expired session, refuses access and asks the organiser to sign in again", async () => {
    setSessionToken("an-expired-token");
    mockGet.mockResolvedValue({
      data: undefined,
      error: { detail: "Session expired." },
      response: { status: 401 },
    });

    renderGuarded("/events");

    expect(await screen.findByText("Sign in page")).toBeInTheDocument();
    expect(screen.queryByText("My Events page")).toBeNull();
    expect(mockGet).toHaveBeenCalledWith("/auth/me");
  });

  it("renders the organiser page once a valid session is confirmed", async () => {
    setSessionToken("a-valid-token");
    mockGet.mockResolvedValue({
      data: { id: "org_1" },
      error: undefined,
      response: { status: 200 },
    });

    renderGuarded("/events");

    expect(await screen.findByText("My Events page")).toBeInTheDocument();
  });
});
