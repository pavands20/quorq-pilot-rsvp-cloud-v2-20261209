import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import Screen from "./EventDetail";

const mockDelete = vi.fn();
const mockPatch = vi.fn();
const mockGet = vi.fn();
vi.mock("@/api/client", () => ({
  api: {
    DELETE: (...args: unknown[]) => mockDelete(...args),
    PATCH: (...args: unknown[]) => mockPatch(...args),
    GET: (...args: unknown[]) => mockGet(...args),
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

const GUEST_LIST_RESPONSE = {
  data: {
    guests: [
      {
        id: "r1",
        name: "Nadia Rahimi",
        email: "nadia.rahimi@fastmail.com",
        response: "yes",
        extraGuests: 2,
        answeredAt: "2026-12-08T19:42:00Z",
      },
      {
        id: "r3",
        name: "Priya Sandhu",
        email: "priya.sandhu@gmail.com",
        response: "maybe",
        extraGuests: 0,
        answeredAt: "2026-12-07T21:03:00Z",
      },
    ],
    headcount: 3,
  },
  error: undefined,
  response: { status: 200 },
};

beforeEach(() => {
  mockGet.mockResolvedValue(GUEST_LIST_RESPONSE);
});

afterEach(() => {
  mockDelete.mockReset();
  mockPatch.mockReset();
  mockGet.mockReset();
});

describe("EventDetail screen", () => {
  it("[AC-037] downloads the guest list CSV for this event", async () => {
    mockGet.mockImplementation((path: string) => {
      if (path === "/events/{event_id}/rsvps.csv") {
        return Promise.resolve({
          data: "name,email,response,extra_guests,answered_at\nNadia Rahimi,nadia.rahimi@fastmail.com,yes,2,2026-12-08T19:42:00Z\n",
          error: undefined,
          response: { status: 200 },
        });
      }
      return Promise.resolve(GUEST_LIST_RESPONSE);
    });
    const clickSpy = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
    const createObjectURL = vi.fn().mockReturnValue("blob:mock");
    const revokeObjectURL = vi.fn();
    Object.assign(URL, { createObjectURL, revokeObjectURL });

    renderScreen();
    await screen.findByText("Nadia Rahimi");

    fireEvent.click(screen.getByRole("button", { name: /Download CSV/ }));

    await waitFor(() =>
      expect(mockGet).toHaveBeenCalledWith("/events/{event_id}/rsvps.csv", {
        params: { path: { event_id: "evt_8812" } },
      }),
    );
    await waitFor(() => expect(clickSpy).toHaveBeenCalled());
    expect(screen.getByText("Guest list downloaded.")).toBeInTheDocument();

    clickSpy.mockRestore();
  });

  it("[AC-037] shows an error and does not download when the export fails", async () => {
    mockGet.mockImplementation((path: string) => {
      if (path === "/events/{event_id}/rsvps.csv") {
        return Promise.resolve({
          data: undefined,
          error: { detail: "Event not found." },
          response: { status: 404 },
        });
      }
      return Promise.resolve(GUEST_LIST_RESPONSE);
    });
    renderScreen();
    await screen.findByText("Nadia Rahimi");

    fireEvent.click(screen.getByRole("button", { name: /Download CSV/ }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Event not found.");
  });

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

  it("[AC-034] shows each guest's name, email, response, extras and answer time, plus the Yes headcount", async () => {
    renderScreen();

    expect(await screen.findByText("Nadia Rahimi")).toBeInTheDocument();
    expect(mockGet).toHaveBeenCalledWith("/events/{event_id}/rsvps", {
      params: { path: { event_id: "evt_8812" }, query: {} },
    });
    expect(screen.getByText("nadia.rahimi@fastmail.com")).toBeInTheDocument();
    expect(screen.getAllByText("Yes").length).toBeGreaterThan(0);
    expect(screen.getByText("2")).toBeInTheDocument();
    expect(screen.getByText("Priya Sandhu")).toBeInTheDocument();
    // headcount from the API (3), shown even though only 2 of the guests answered Yes/Maybe here
    expect(screen.getByText("3")).toBeInTheDocument();
  });

  it("[AC-034] shows an empty guest list without an error when the event has no answers yet", async () => {
    mockGet.mockResolvedValue({
      data: { guests: [], headcount: 0 },
      error: undefined,
      response: { status: 200 },
    });
    renderScreen();

    expect(
      await screen.findByText(
        "No answers yet. Copy the public link above and send it to your guests.",
      ),
    ).toBeInTheDocument();
  });

  it("[AC-034] shows a message and keeps the event safe when the guest list fails to load", async () => {
    mockGet.mockResolvedValue({
      data: undefined,
      error: { detail: "Server error" },
      response: { status: 500 },
    });
    renderScreen();

    expect(
      await screen.findByText("The guest list did not load. Your event and its answers are safe."),
    ).toBeInTheDocument();
  });

  it("[AC-035] filtering by response reloads the list with the matching filter", async () => {
    renderScreen();
    await screen.findByText("Nadia Rahimi");

    mockGet.mockResolvedValue({
      data: {
        guests: [
          {
            id: "r1",
            name: "Nadia Rahimi",
            email: "nadia.rahimi@fastmail.com",
            response: "yes",
            extraGuests: 2,
            answeredAt: "2026-12-08T19:42:00Z",
          },
        ],
        headcount: 3,
      },
      error: undefined,
      response: { status: 200 },
    });

    fireEvent.click(screen.getByRole("button", { name: "Yes" }));

    await waitFor(() =>
      expect(mockGet).toHaveBeenLastCalledWith("/events/{event_id}/rsvps", {
        params: { path: { event_id: "evt_8812" }, query: { response: "yes" } },
      }),
    );
    expect(screen.queryByText("Priya Sandhu")).not.toBeInTheDocument();
    expect(screen.getByText("Nadia Rahimi")).toBeInTheDocument();
  });

  it("[AC-035] shows the filtered empty message when no guest matches the chosen response", async () => {
    renderScreen();
    await screen.findByText("Nadia Rahimi");

    mockGet.mockResolvedValue({
      data: { guests: [], headcount: 3 },
      error: undefined,
      response: { status: 200 },
    });
    fireEvent.click(screen.getByRole("button", { name: "No" }));

    expect(
      await screen.findByText("No no answers. Try another response filter."),
    ).toBeInTheDocument();
  });
});
