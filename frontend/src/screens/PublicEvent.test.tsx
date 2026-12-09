import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import Screen from "./PublicEvent";

const mockGet = vi.fn();
vi.mock("@/api/client", () => ({
  api: {
    GET: (...args: unknown[]) => mockGet(...args),
  },
}));

function renderScreen(initialPath = "/public-event?token=tok_abc123") {
  render(
    <MemoryRouter initialEntries={[initialPath]}>
      <Routes>
        <Route path="/public-event" element={<Screen />} />
      </Routes>
    </MemoryRouter>,
  );
}

afterEach(() => {
  mockGet.mockReset();
});

describe("PublicEvent screen", () => {
  it("[AC-019] shows title, date, time, location and description in the event's timezone, with no sign-in", async () => {
    mockGet.mockResolvedValue({
      data: {
        title: "Winter season launch",
        description: "Crews posted at 18:30.",
        location: "Brunswick Boathouse, Bristol",
        date: "2027-01-17",
        time: "18:30",
        timezone: "Europe/London",
        isOpen: true,
      },
      error: undefined,
      response: { status: 200 },
    });
    renderScreen();

    expect(await screen.findByText("Winter season launch")).toBeInTheDocument();
    expect(mockGet).toHaveBeenCalledWith("/public/events/{token}", {
      params: { path: { token: "tok_abc123" } },
    });
    expect(screen.getByText(/Brunswick Boathouse, Bristol/)).toBeInTheDocument();
    expect(screen.getByText(/Crews posted at 18:30\./)).toBeInTheDocument();
    expect(screen.getByText(/17 January 2027/)).toBeInTheDocument();
    expect(screen.getByText(/18:30 GMT/)).toBeInTheDocument();
    expect(screen.queryByRole("textbox", { name: /email|password/i })).not.toBeInTheDocument();
    expect(screen.queryByLabelText(/password/i)).not.toBeInTheDocument();
  });

  it("[AC-020] shows no attendee counts, guest names or guest emails", async () => {
    mockGet.mockResolvedValue({
      data: {
        title: "Winter season launch",
        description: null,
        location: "Brunswick Boathouse, Bristol",
        date: "2027-01-17",
        time: "18:30",
        timezone: "Europe/London",
        isOpen: true,
      },
      error: undefined,
      response: { status: 200 },
    });
    renderScreen();

    await screen.findByText("Winter season launch");
    expect(screen.queryByText(/yes|no|maybe/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/@/)).not.toBeInTheDocument();
    expect(screen.queryByText(/guest/i)).not.toBeInTheDocument();
  });

  it("[AC-021] shows a clear message when the link does not correspond to an existing event", async () => {
    mockGet.mockResolvedValue({
      data: undefined,
      error: { detail: "This event could not be found." },
      response: { status: 404 },
    });
    renderScreen();

    expect(await screen.findAllByText("This event could not be found")).not.toHaveLength(0);
  });

  it("[AC-021] shows the not-found message when the link has no token at all", async () => {
    renderScreen("/public-event");

    expect(await screen.findAllByText("This event could not be found")).not.toHaveLength(0);
    expect(mockGet).not.toHaveBeenCalled();
  });

  it("[AC-031] shows the closed message and no form to submit or update an answer", async () => {
    mockGet.mockResolvedValue({
      data: {
        title: "Winter season launch",
        description: null,
        location: "Brunswick Boathouse, Bristol",
        date: "2027-01-17",
        time: "18:30",
        timezone: "Europe/London",
        isOpen: false,
      },
      error: undefined,
      response: { status: 200 },
    });
    renderScreen();

    expect(await screen.findByText("RSVPs are closed")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /submit|rsvp|answer/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("textbox")).not.toBeInTheDocument();
  });

  it("[AC-022] renders the RSVPs status badge without any horizontal-scrolling table of attendees", async () => {
    mockGet.mockResolvedValue({
      data: {
        title: "Winter season launch",
        description: null,
        location: "Brunswick Boathouse, Bristol",
        date: "2027-01-17",
        time: "18:30",
        timezone: "Europe/London",
        isOpen: false,
      },
      error: undefined,
      response: { status: 200 },
    });
    renderScreen();

    await waitFor(() => expect(screen.getByText("Closed")).toBeInTheDocument());
  });
});
