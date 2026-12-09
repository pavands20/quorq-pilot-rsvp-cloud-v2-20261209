import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import { clearSessionToken, getSessionToken, setSessionToken } from "@/lib/api";

import App from "@/App";
import Screen from "./SignIn";

const mockPost = vi.fn();
// The session guard (US-003) checks `/auth/me` before an organiser page renders;
// these tests are about sign-in/sign-up/sign-out, so the session it finds is always
// valid unless a test says otherwise.
vi.mock("@/api/client", () => ({
  api: {
    POST: (...args: unknown[]) => mockPost(...args),
    GET: () =>
      Promise.resolve({ data: { id: "org_1" }, error: undefined, response: { status: 200 } }),
  },
}));

function renderScreen() {
  render(
    <MemoryRouter>
      <Screen />
    </MemoryRouter>,
  );
}

function switchToSignUp() {
  fireEvent.click(screen.getByRole("button", { name: "Create an organiser account" }));
}

afterEach(() => {
  mockPost.mockReset();
  clearSessionToken();
});

describe("SignIn screen: sign-up", () => {
  it("[AC-001] creates the account, stores the session token and signs the organiser in", async () => {
    mockPost.mockResolvedValue({
      data: { id: "org_1", token: "a-session-token" },
      error: undefined,
      response: { status: 201 },
    });
    renderScreen();
    switchToSignUp();

    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "new.organiser@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "longenoughpassword" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    await waitFor(() =>
      expect(screen.getByRole("status")).toHaveTextContent(
        "Account created for new.organiser@example.com",
      ),
    );
    expect(mockPost).toHaveBeenCalledWith("/auth/signup", {
      body: { email: "new.organiser@example.com", password: "longenoughpassword" },
    });
    expect(getSessionToken()).toBe("a-session-token");
  });

  it("[AC-002] refuses a password shorter than 8 characters without calling the API", async () => {
    renderScreen();
    switchToSignUp();

    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "short.pw@example.com" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "short1" } });
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    expect(
      await screen.findByText("Your password needs at least 8 characters."),
    ).toBeInTheDocument();
    expect(mockPost).not.toHaveBeenCalled();
  });

  it("[AC-002] shows the field-level message the API returns for an invalid email", async () => {
    mockPost.mockResolvedValue({
      data: undefined,
      error: { detail: "The email field is invalid: it is not a valid email address." },
      response: { status: 400 },
    });
    renderScreen();
    switchToSignUp();

    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "not-an-email" } });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "longenoughpassword" },
    });
    // A native `type="email"` input blocks `submit` on an invalid-looking value before React
    // ever sees it, so the form's own `submit` event is fired directly: this is the
    // server's rejection (AC-002), not the browser's.
    fireEvent.submit(screen.getByRole("button", { name: "Create account" }).closest("form"));

    expect(
      await screen.findByText("The email field is invalid: it is not a valid email address."),
    ).toBeInTheDocument();
    expect(screen.queryByRole("status")).toBeNull();
  });

  it("[AC-003] refuses sign-up with a clear duplicate-email message and does not sign in", async () => {
    mockPost.mockResolvedValue({
      data: undefined,
      error: { detail: "This email is already registered." },
      response: { status: 409 },
    });
    renderScreen();
    switchToSignUp();

    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "existing@example.com" } });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "longenoughpassword" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    expect(await screen.findByText("This email is already registered.")).toBeInTheDocument();
    expect(screen.queryByRole("status")).toBeNull();
    expect(getSessionToken()).toBeNull();
  });
});

describe("SignIn screen: sign-in", () => {
  it("[AC-004] signs the organiser in, stores the session token, and reaches My Events", async () => {
    mockPost.mockResolvedValue({
      data: { token: "a-session-token" },
      error: undefined,
      response: { status: 200 },
    });
    render(
      <MemoryRouter initialEntries={["/sign-in"]}>
        <App />
      </MemoryRouter>,
    );

    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "organiser@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "correct-password" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() =>
      expect(screen.getByRole("status")).toHaveTextContent("Signed in as organiser@example.com"),
    );
    expect(mockPost).toHaveBeenCalledWith("/auth/signin", {
      body: { email: "organiser@example.com", password: "correct-password" },
    });
    expect(getSessionToken()).toBe("a-session-token");

    fireEvent.click(screen.getByRole("button", { name: "Go to my events" }));
    expect(await screen.findByRole("link", { name: "My Events" })).toBeInTheDocument();
  });

  it("[AC-005] refuses a wrong email or password with a generic message, without starting a session", async () => {
    mockPost.mockResolvedValue({
      data: undefined,
      error: { detail: "Incorrect email or password." },
      response: { status: 401 },
    });
    renderScreen();

    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "organiser@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "wrong-password" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Incorrect email or password.");
    expect(screen.queryByRole("status")).toBeNull();
    expect(getSessionToken()).toBeNull();
  });
});

describe("Organiser pages: session guard and sign-out (AC-006)", () => {
  it("[AC-006] sends a visitor with no session to sign in instead of My Events", () => {
    render(
      <MemoryRouter initialEntries={["/events"]}>
        <App />
      </MemoryRouter>,
    );

    expect(screen.queryByRole("link", { name: "My Events" })).toBeNull();
    expect(screen.getByRole("heading", { name: "Sign in" })).toBeInTheDocument();
  });

  it("[AC-006] signing out ends the session and the organiser can no longer reach My Events", async () => {
    setSessionToken("a-session-token");
    mockPost.mockResolvedValue({
      data: { revoked: true },
      error: undefined,
      response: { status: 200 },
    });
    const { unmount } = render(
      <MemoryRouter initialEntries={["/events"]}>
        <App />
      </MemoryRouter>,
    );

    expect(await screen.findByRole("link", { name: "My Events" })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Sign out/ }));

    await waitFor(() => expect(getSessionToken()).toBeNull());
    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    unmount();

    render(
      <MemoryRouter initialEntries={["/events"]}>
        <App />
      </MemoryRouter>,
    );
    expect(screen.queryByRole("link", { name: "My Events" })).toBeNull();
  });
});
