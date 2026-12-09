import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import Screen from "./EventForm";

const mockPost = vi.fn();
const mockGet = vi.fn();
const mockPatch = vi.fn();
vi.mock("@/api/client", () => ({
  api: {
    POST: (...args: unknown[]) => mockPost(...args),
    GET: (...args: unknown[]) => mockGet(...args),
    PATCH: (...args: unknown[]) => mockPatch(...args),
  },
}));

function renderScreen(initialPath = "/event-form") {
  render(
    <MemoryRouter initialEntries={[initialPath]}>
      <Routes>
        <Route path="/event-form" element={<Screen />} />
      </Routes>
    </MemoryRouter>,
  );
}

function fillRequiredFields() {
  fireEvent.change(screen.getByLabelText("Title"), {
    target: { value: "Annual Charity Gala" },
  });
  fireEvent.change(screen.getByLabelText("Location"), {
    target: { value: "123 Main St, Springfield" },
  });
  fireEvent.change(screen.getByLabelText("Date"), { target: { value: "2027-02-05" } });
  fireEvent.change(screen.getByLabelText("Start time"), { target: { value: "17:00" } });
}

afterEach(() => {
  mockPost.mockReset();
  mockGet.mockReset();
  mockPatch.mockReset();
});

describe("EventForm screen", () => {
  it("[AC-009] creates the event and shows the resulting public link", async () => {
    mockPost.mockResolvedValue({
      data: { id: "evt_1", publicToken: "k7m2-xq9f-rb41" },
      error: undefined,
      response: { status: 201 },
    });
    renderScreen();
    fillRequiredFields();

    fireEvent.click(screen.getByRole("button", { name: "Create event" }));

    await waitFor(() =>
      expect(screen.getByRole("status")).toHaveTextContent("rsvp.page/e/k7m2-xq9f-rb41"),
    );
    expect(mockPost).toHaveBeenCalledWith("/events", {
      body: {
        title: "Annual Charity Gala",
        description: undefined,
        location: "123 Main St, Springfield",
        date: "2027-02-05",
        time: "17:00",
        timezone: "Europe/London",
        capacity: undefined,
      },
    });
  });

  it("[AC-011] refuses a missing title without calling the API", async () => {
    renderScreen();
    fireEvent.change(screen.getByLabelText("Location"), {
      target: { value: "123 Main St, Springfield" },
    });
    fireEvent.change(screen.getByLabelText("Date"), { target: { value: "2027-02-05" } });
    fireEvent.change(screen.getByLabelText("Start time"), { target: { value: "17:00" } });

    fireEvent.click(screen.getByRole("button", { name: "Create event" }));

    expect(
      await screen.findByText("Enter a title so guests know what they are answering."),
    ).toBeInTheDocument();
    expect(mockPost).not.toHaveBeenCalled();
  });

  it("[AC-010] refuses a capacity that is not a whole number between 1 and 1000 without calling the API", async () => {
    renderScreen();
    fillRequiredFields();
    fireEvent.change(screen.getByLabelText("Capacity"), { target: { value: "1001" } });

    fireEvent.click(screen.getByRole("button", { name: "Create event" }));

    expect(
      await screen.findByText(
        "Capacity must be a whole number from 1 to 1000. Leave it empty for unlimited.",
      ),
    ).toBeInTheDocument();
    expect(mockPost).not.toHaveBeenCalled();
  });

  it("[AC-011] leaves capacity empty and the event is created with it unlimited", async () => {
    mockPost.mockResolvedValue({
      data: { id: "evt_2", publicToken: "abcd-efgh-ijkl" },
      error: undefined,
      response: { status: 201 },
    });
    renderScreen();
    fillRequiredFields();

    fireEvent.click(screen.getByRole("button", { name: "Create event" }));

    await waitFor(() => expect(mockPost).toHaveBeenCalled());
    expect(mockPost).toHaveBeenCalledWith(
      "/events",
      expect.objectContaining({ body: expect.objectContaining({ capacity: undefined }) }),
    );
  });

  it("[AC-011] shows the API's clear message naming the field when the start time is in the past", async () => {
    mockPost.mockResolvedValue({
      data: undefined,
      error: { detail: "The date/time field is invalid: it must be in the future." },
      response: { status: 400 },
    });
    renderScreen();
    fillRequiredFields();

    fireEvent.click(screen.getByRole("button", { name: "Create event" }));

    expect(
      await screen.findByText("The date/time field is invalid: it must be in the future."),
    ).toBeInTheDocument();
  });

  it("[AC-011] shows the API's clear message naming the field when the title exceeds the length limit", async () => {
    mockPost.mockResolvedValue({
      data: undefined,
      error: { detail: "The title field is invalid: it must be at most 120 characters." },
      response: { status: 400 },
    });
    renderScreen();
    fillRequiredFields();

    fireEvent.click(screen.getByRole("button", { name: "Create event" }));

    expect(
      await screen.findByText("The title field is invalid: it must be at most 120 characters."),
    ).toBeInTheDocument();
  });

  it("[AC-012] loads an owned event in edit mode, saves changes and shows them applied", async () => {
    mockGet.mockResolvedValue({
      data: {
        id: "evt_9",
        title: "Annual Charity Gala",
        description: null,
        location: "123 Main St, Springfield",
        date: "2027-02-05",
        time: "17:00",
        timezone: "Europe/London",
        capacity: null,
        publicToken: "k7m2-xq9f-rb41",
      },
      error: undefined,
      response: { status: 200 },
    });
    mockPatch.mockResolvedValue({
      data: { id: "evt_9", publicToken: "k7m2-xq9f-rb41" },
      error: undefined,
      response: { status: 200 },
    });

    renderScreen("/event-form?id=evt_9");

    expect(await screen.findByLabelText("Title")).toHaveValue("Annual Charity Gala");
    expect(mockGet).toHaveBeenCalledWith("/events/{event_id}", {
      params: { path: { event_id: "evt_9" } },
    });

    fireEvent.change(screen.getByLabelText("Title"), {
      target: { value: "Annual Charity Gala (rescheduled)" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save changes" }));

    await waitFor(() =>
      expect(screen.getByRole("status")).toHaveTextContent(
        "Your changes are saved and shown on the public page.",
      ),
    );
    expect(mockPatch).toHaveBeenCalledWith("/events/{event_id}", {
      params: { path: { event_id: "evt_9" } },
      body: expect.objectContaining({ title: "Annual Charity Gala (rescheduled)" }),
    });
  });

  it("[AC-013] refuses to show or edit an event that belongs to another organiser", async () => {
    mockGet.mockResolvedValue({
      data: undefined,
      error: { detail: "Event not found." },
      response: { status: 404 },
    });

    renderScreen("/event-form?id=evt_other");

    expect(await screen.findByText("This event is not yours")).toBeInTheDocument();
    expect(
      screen.getByText("Only the organiser who created this event can view or change it."),
    ).toBeInTheDocument();
    expect(screen.queryByLabelText("Title")).not.toBeInTheDocument();
    expect(mockPatch).not.toHaveBeenCalled();
  });
});
