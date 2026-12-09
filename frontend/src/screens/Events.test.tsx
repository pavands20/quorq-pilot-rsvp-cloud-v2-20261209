import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import Screen from "./Events";

const mockGet = vi.fn();
vi.mock("@/api/client", () => ({
  api: {
    GET: (...args: unknown[]) => mockGet(...args),
    POST: vi.fn().mockResolvedValue({ data: undefined, error: undefined }),
    DELETE: vi.fn(),
  },
}));

function renderScreen() {
  render(
    <MemoryRouter initialEntries={["/events"]}>
      <Screen />
    </MemoryRouter>,
  );
}

afterEach(() => {
  mockGet.mockReset();
});

describe("Events screen (My Events)", () => {
  it("[AC-017] shows a loading state while the list is being fetched", () => {
    mockGet.mockReturnValue(new Promise(() => {})); // never resolves
    renderScreen();

    expect(screen.getByText("Fetching your events and their RSVP counts.")).toBeInTheDocument();
  });

  it("[AC-017] lists only the fetched events, upcoming first then past, with date, title and Yes/No/Maybe counts", async () => {
    mockGet.mockResolvedValue({
      data: [
        {
          id: "evt_past",
          title: "Kit collection evening",
          date: "2020-01-05",
          time: "18:00",
          timezone: "Europe/London",
          yes_count: 33,
          no_count: 5,
          maybe_count: 11,
        },
        {
          id: "evt_future",
          title: "Beginners' 5k intro run",
          date: "2099-12-13",
          time: "09:30",
          timezone: "Europe/London",
          yes_count: 19,
          no_count: 1,
          maybe_count: 5,
        },
      ],
      error: undefined,
    });
    renderScreen();

    expect(await screen.findByText("Beginners' 5k intro run")).toBeInTheDocument();
    expect(mockGet).toHaveBeenCalledWith("/events");

    fireEvent.click(screen.getByRole("button", { name: /All/ }));

    const titles = screen.getAllByText(/Beginners' 5k intro run|Kit collection evening/);
    const titleTexts = titles.map((el) => el.textContent);
    expect(titleTexts.indexOf("Beginners' 5k intro run")).toBeLessThan(
      titleTexts.indexOf("Kit collection evening"),
    );

    expect(screen.getAllByText("19").length).toBeGreaterThan(0);
  });

  it("[AC-018] renders exactly the organiser's own events the API returns, never more", async () => {
    mockGet.mockResolvedValue({
      data: [
        {
          id: "evt_mine",
          title: "My only event",
          date: "2099-01-01",
          time: "10:00",
          timezone: "Europe/London",
          yes_count: 2,
          no_count: 0,
          maybe_count: 1,
        },
      ],
      error: undefined,
    });
    renderScreen();

    expect(await screen.findByText("My only event")).toBeInTheDocument();
    expect(screen.getAllByRole("row")).toHaveLength(2); // header row + the one event
  });

  it("[AC-017] shows the empty state when the organiser has no events", async () => {
    mockGet.mockResolvedValue({ data: [], error: undefined });
    renderScreen();

    expect(await screen.findByText("No events yet")).toBeInTheDocument();
  });

  it("[AC-017] shows an error state when the list fails to load", async () => {
    mockGet.mockResolvedValue({ data: undefined, error: { detail: "Service unavailable." } });
    renderScreen();

    expect(await screen.findByText("Reload did not finish.")).toBeInTheDocument();
  });
});
