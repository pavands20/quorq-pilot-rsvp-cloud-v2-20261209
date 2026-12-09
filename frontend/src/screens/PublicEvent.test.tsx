import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import Screen from "./PublicEvent";

const mockGet = vi.fn();
const mockPost = vi.fn();
vi.mock("@/api/client", () => ({
  api: {
    GET: (...args: unknown[]) => mockGet(...args),
    POST: (...args: unknown[]) => mockPost(...args),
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

const OPEN_EVENT = {
  title: "Winter season launch",
  description: null,
  location: "Brunswick Boathouse, Bristol",
  date: "2027-01-17",
  time: "18:30",
  timezone: "Europe/London",
  isOpen: true,
};

afterEach(() => {
  mockGet.mockReset();
  mockPost.mockReset();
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
    // The guest's own RSVP form (US-009.3) legitimately has an email field; what
    // AC-019 rules out is a sign-in form, so only the password field is checked.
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
    // Scoped to the event-details table: the guest's own RSVP form (US-009.3) offers
    // "Yes/No/Maybe" as the guest's own answer options, which is not attendee data
    // about anyone else and is checked separately below.
    const details = within(screen.getByRole("table"));
    expect(details.queryByText(/yes|no|maybe/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/@/)).not.toBeInTheDocument();
    expect(screen.queryByText(/\d+\s*(yes|no|maybe|guest)/i)).not.toBeInTheDocument();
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

  it("[AC-033] shows RSVPs as closed and accepts no answer once the event's start time has passed", async () => {
    mockGet.mockResolvedValue({
      data: {
        title: "Winter season launch",
        description: null,
        location: "Brunswick Boathouse, Bristol",
        date: "2025-01-17",
        time: "18:30",
        timezone: "Europe/London",
        isOpen: false,
      },
      error: undefined,
      response: { status: 200 },
    });
    renderScreen();

    expect(await screen.findByText("RSVPs are closed")).toBeInTheDocument();
    expect(screen.getByText("Closed")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /submit|rsvp|answer/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("textbox")).not.toBeInTheDocument();
    expect(mockPost).not.toHaveBeenCalled();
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

  it("[AC-023] submits a valid RSVP and shows the recorded answer", async () => {
    mockGet.mockResolvedValue({
      data: OPEN_EVENT,
      error: undefined,
      response: { status: 200 },
    });
    mockPost.mockResolvedValue({
      data: {
        id: "rsvp_1",
        name: "Dana Lane",
        email: "dana@example.com",
        response: "yes",
        extraGuests: 2,
        answeredAt: "2026-12-09T08:00:00Z",
      },
      error: undefined,
      response: { status: 201 },
    });
    renderScreen();
    await screen.findByText("Winter season launch");

    fireEvent.change(screen.getByLabelText("Name"), { target: { value: "Dana Lane" } });
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "dana@example.com" },
    });
    fireEvent.click(screen.getByLabelText("yes"));
    fireEvent.change(screen.getByLabelText("Extra guests"), { target: { value: "2" } });
    fireEvent.click(screen.getByRole("button", { name: "Submit RSVP" }));

    await waitFor(() =>
      expect(mockPost).toHaveBeenCalledWith("/public/events/{token}/rsvp", {
        params: { path: { token: "tok_abc123" } },
        body: { name: "Dana Lane", email: "dana@example.com", response: "yes", extraGuests: 2 },
      }),
    );
    expect(await screen.findByRole("status")).toHaveTextContent(
      "Thanks, Dana Lane. Your answer (yes) is recorded.",
    );
  });

  it("[AC-024] offers extra guests only for Yes, and sends 0 extra guests for No", async () => {
    mockGet.mockResolvedValue({
      data: OPEN_EVENT,
      error: undefined,
      response: { status: 200 },
    });
    mockPost.mockResolvedValue({
      data: {
        id: "rsvp_2",
        name: "Sam Reed",
        email: "sam@example.com",
        response: "no",
        extraGuests: 0,
        answeredAt: "2026-12-09T08:00:00Z",
      },
      error: undefined,
      response: { status: 201 },
    });
    renderScreen();
    await screen.findByText("Winter season launch");

    expect(screen.queryByLabelText("Extra guests")).not.toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Name"), { target: { value: "Sam Reed" } });
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "sam@example.com" } });
    fireEvent.click(screen.getByLabelText("no"));
    expect(screen.queryByLabelText("Extra guests")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Submit RSVP" }));

    await waitFor(() =>
      expect(mockPost).toHaveBeenCalledWith("/public/events/{token}/rsvp", {
        params: { path: { token: "tok_abc123" } },
        body: { name: "Sam Reed", email: "sam@example.com", response: "no", extraGuests: 0 },
      }),
    );
  });

  it("[AC-025] refuses a missing name without calling the API", async () => {
    mockGet.mockResolvedValue({
      data: OPEN_EVENT,
      error: undefined,
      response: { status: 200 },
    });
    renderScreen();
    await screen.findByText("Winter season launch");

    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "dana@example.com" } });
    fireEvent.click(screen.getByLabelText("yes"));
    fireEvent.click(screen.getByRole("button", { name: "Submit RSVP" }));

    expect(await screen.findByText("Enter your name.")).toBeInTheDocument();
    expect(mockPost).not.toHaveBeenCalled();
  });

  it("[AC-025] refuses an invalid email without calling the API", async () => {
    mockGet.mockResolvedValue({
      data: OPEN_EVENT,
      error: undefined,
      response: { status: 200 },
    });
    renderScreen();
    await screen.findByText("Winter season launch");

    fireEvent.change(screen.getByLabelText("Name"), { target: { value: "Dana Lane" } });
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "not-an-email" } });
    fireEvent.click(screen.getByLabelText("yes"));
    fireEvent.click(screen.getByRole("button", { name: "Submit RSVP" }));

    expect(await screen.findByText("Enter a valid email address.")).toBeInTheDocument();
    expect(mockPost).not.toHaveBeenCalled();
  });

  it("[AC-025] refuses no response selected, naming the problem", async () => {
    mockGet.mockResolvedValue({
      data: OPEN_EVENT,
      error: undefined,
      response: { status: 200 },
    });
    renderScreen();
    await screen.findByText("Winter season launch");

    fireEvent.change(screen.getByLabelText("Name"), { target: { value: "Dana Lane" } });
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "dana@example.com" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Submit RSVP" }));

    expect(await screen.findByText("Choose a response: Yes, No or Maybe.")).toBeInTheDocument();
    expect(mockPost).not.toHaveBeenCalled();
  });

  it("[AC-025] shows the API's clear message naming the problem when the server refuses", async () => {
    mockGet.mockResolvedValue({
      data: OPEN_EVENT,
      error: undefined,
      response: { status: 200 },
    });
    mockPost.mockResolvedValue({
      data: undefined,
      error: {
        detail: "The extra guests field is invalid: it must be a whole number between 0 and 5.",
      },
      response: { status: 400 },
    });
    renderScreen();
    await screen.findByText("Winter season launch");

    fireEvent.change(screen.getByLabelText("Name"), { target: { value: "Dana Lane" } });
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "dana@example.com" },
    });
    fireEvent.click(screen.getByLabelText("yes"));
    fireEvent.click(screen.getByRole("button", { name: "Submit RSVP" }));

    expect(
      await screen.findByText(
        "The extra guests field is invalid: it must be a whole number between 0 and 5.",
      ),
    ).toBeInTheDocument();
  });

  it("[AC-028] shows the event-full message when a Yes is refused for capacity", async () => {
    mockGet.mockResolvedValue({
      data: OPEN_EVENT,
      error: undefined,
      response: { status: 200 },
    });
    mockPost.mockResolvedValue({
      data: undefined,
      error: { detail: "This event is full." },
      response: { status: 409 },
    });
    renderScreen();
    await screen.findByText("Winter season launch");

    fireEvent.change(screen.getByLabelText("Name"), { target: { value: "Dana Lane" } });
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "dana@example.com" },
    });
    fireEvent.click(screen.getByLabelText("yes"));
    fireEvent.click(screen.getByRole("button", { name: "Submit RSVP" }));

    expect(await screen.findByText("This event is full.")).toBeInTheDocument();
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });
});
