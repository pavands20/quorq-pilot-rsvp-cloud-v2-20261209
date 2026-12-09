import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import Screen from "./EventDetail";

const mockDelete = vi.fn();
const mockPatch = vi.fn();
vi.mock("@/api/client", () => ({
  api: {
    DELETE: (...args: unknown[]) => mockDelete(...args),
    PATCH: (...args: unknown[]) => mockPatch(...args),
  },
}));

function renderScreen(initialPath = "/event-detail?id=evt_8812") {
  render(
    <MemoryRouter initialEntries={[initialPath]}>
      <Routes>
        <Route path="/event-detail" element={<Screen />} />
      </Routes>
    </MemoryRouter>,
  );
}

afterEach(() => {
  mockDelete.mockReset();
  mockPatch.mockReset();
});

describe("EventDetail screen", () => {
  it("[AC-014] asks for confirmation before anything is removed", () => {
    renderScreen();

    fireEvent.click(screen.getByRole("button", { name: /Delete event/ }));

    expect(screen.getByRole("dialog")).toBeInTheDocument();
    expect(screen.getByText(/Delete Winter Supper and Awards Night\?/)).toBeInTheDocument();
    expect(mockDelete).not.toHaveBeenCalled();
  });

  it("[AC-015] deletes the event once confirmed and shows it is gone for good", async () => {
    mockDelete.mockResolvedValue({ data: undefined, error: undefined, response: { status: 204 } });
    renderScreen();

    fireEvent.click(screen.getByRole("button", { name: /Delete event/ }));
    fireEvent.click(screen.getByRole("dialog").querySelector("button:last-of-type") as Element);

    await waitFor(() => expect(screen.getByText("Event deleted")).toBeInTheDocument());
    expect(mockDelete).toHaveBeenCalledWith("/events/{event_id}", {
      params: { path: { event_id: "evt_8812" } },
    });
    expect(
      screen.getByText(/no longer opens an event|The public link no longer opens an event/),
    ).toBeInTheDocument();
  });

  it("[AC-016] refuses deletion of another organiser's event and keeps it in place", async () => {
    mockDelete.mockResolvedValue({
      data: undefined,
      error: { detail: "Event not found." },
      response: { status: 404 },
    });
    renderScreen();

    fireEvent.click(screen.getByRole("button", { name: /Delete event/ }));
    fireEvent.click(screen.getByRole("dialog").querySelector("button:last-of-type") as Element);

    expect(await screen.findByRole("alert")).toHaveTextContent("Event not found.");
    expect(screen.queryByText("Event deleted")).not.toBeInTheDocument();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("[AC-031] closes RSVPs and shows the closed message on the public page", async () => {
    mockPatch.mockResolvedValue({
      data: { id: "evt_8812", isOpen: false },
      error: undefined,
      response: { status: 200 },
    });
    renderScreen();

    fireEvent.click(screen.getByRole("button", { name: /Close RSVPs/ }));

    await waitFor(() => expect(screen.getByText("RSVPs are closed")).toBeInTheDocument());
    expect(mockPatch).toHaveBeenCalledWith("/events/{event_id}/rsvp-status", {
      params: { path: { event_id: "evt_8812" } },
      body: { status: "closed" },
    });
    expect(screen.getByText(/No new or changed answers are accepted/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Reopen RSVPs/ })).toBeInTheDocument();
  });

  it("[AC-032] reopens RSVPs once the start time has not passed", async () => {
    mockPatch.mockResolvedValue({
      data: { id: "evt_8812", isOpen: false },
      error: undefined,
      response: { status: 200 },
    });
    renderScreen();
    fireEvent.click(screen.getByRole("button", { name: /Close RSVPs/ }));
    await waitFor(() => expect(screen.getByText("RSVPs are closed")).toBeInTheDocument());

    mockPatch.mockResolvedValue({
      data: { id: "evt_8812", isOpen: true },
      error: undefined,
      response: { status: 200 },
    });
    fireEvent.click(screen.getByRole("button", { name: /Reopen RSVPs/ }));

    await waitFor(() => expect(screen.getByText("Open for answers")).toBeInTheDocument());
    expect(mockPatch).toHaveBeenLastCalledWith("/events/{event_id}/rsvp-status", {
      params: { path: { event_id: "evt_8812" } },
      body: { status: "open" },
    });
    expect(screen.getByText("RSVPs reopened. Guests can answer again.")).toBeInTheDocument();
  });

  it("[AC-032] shows the error and keeps the status unchanged when reopening is refused", async () => {
    mockPatch.mockResolvedValue({
      data: { id: "evt_8812", isOpen: false },
      error: undefined,
      response: { status: 200 },
    });
    renderScreen();
    fireEvent.click(screen.getByRole("button", { name: /Close RSVPs/ }));
    await waitFor(() => expect(screen.getByText("RSVPs are closed")).toBeInTheDocument());

    mockPatch.mockResolvedValue({
      data: undefined,
      error: { detail: "RSVPs cannot be reopened: this event's start time has already passed." },
      response: { status: 400 },
    });
    fireEvent.click(screen.getByRole("button", { name: /Reopen RSVPs/ }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "RSVPs cannot be reopened: this event's start time has already passed.",
    );
    expect(screen.getByText("RSVPs are closed")).toBeInTheDocument();
  });
});
