import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import Screen from "./EventDetail";

const mockDelete = vi.fn();
vi.mock("@/api/client", () => ({
  api: {
    DELETE: (...args: unknown[]) => mockDelete(...args),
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
});
