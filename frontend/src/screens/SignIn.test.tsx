import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import { clearSessionToken, getSessionToken } from "@/lib/api";

import Screen from "./SignIn";

const mockPost = vi.fn();
vi.mock("@/api/client", () => ({
  api: { POST: (...args: unknown[]) => mockPost(...args) },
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
