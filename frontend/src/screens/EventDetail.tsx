// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.
/* eslint-disable @typescript-eslint/no-unused-vars */
import React from "react";
import { useSearchParams } from "react-router-dom";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";
import { api } from "@/api/client";
import { DataTable } from "@/blocks";

const { Button, Separator } = UI;

const { Check, X, Trash, Edit, Filter, Download, ArrowLeft, AlertCircle, CheckCircle } = Icons;

const EVENT = {
  id: "ev_8812",
  title: "Winter Supper and Awards Night",
  date: "Friday 19 December 2026",
  start: "19:00",
  timezone: "Europe/London",
  location: "The Boathouse, 14 Mill Lane, Cambridge",
  capacity: 24,
  link: "rsvps.app/e/qhx-mvtd-rbke",
};

const GUESTS = [
  {
    id: "r1",
    name: "Nadia Rahimi",
    email: "nadia.rahimi@fastmail.com",
    response: "Yes",
    extra_guests: 2,
    answered: "8 Dec 2026, 19:42",
  },
  {
    id: "r2",
    name: "Tom Whitfield",
    email: "t.whitfield@outlook.com",
    response: "Yes",
    extra_guests: 0,
    answered: "8 Dec 2026, 09:15",
  },
  {
    id: "r3",
    name: "Priya Sandhu",
    email: "priya.sandhu@gmail.com",
    response: "Maybe",
    extra_guests: 0,
    answered: "7 Dec 2026, 21:03",
  },
  {
    id: "r4",
    name: "Callum Doherty",
    email: "callum.doherty@proton.me",
    response: "No",
    extra_guests: 0,
    answered: "7 Dec 2026, 18:30",
  },
  {
    id: "r5",
    name: "Esther Bergmann",
    email: "e.bergmann@kabelmail.de",
    response: "Yes",
    extra_guests: 1,
    answered: "6 Dec 2026, 12:48",
  },
  {
    id: "r6",
    name: "Lewis Okonkwo",
    email: "lewis.okonkwo@gmail.com",
    response: "Yes",
    extra_guests: 3,
    answered: "5 Dec 2026, 20:11",
  },
  {
    id: "r7",
    name: "Marta Jelen",
    email: "marta.jelen@zoho.com",
    response: "Maybe",
    extra_guests: 0,
    answered: "5 Dec 2026, 08:27",
  },
  {
    id: "r8",
    name: "Daniel Achterberg",
    email: "d.achterberg@me.com",
    response: "No",
    extra_guests: 0,
    answered: "4 Dec 2026, 16:52",
  },
];

const COLUMNS = [
  { key: "name", label: "Name" },
  { key: "email", label: "Email" },
  { key: "response", label: "Response" },
  { key: "extras", label: "Extra guests" },
  { key: "answered", label: "Answered" },
];

const FILTERS = [
  { key: "all", label: "All" },
  { key: "Yes", label: "Yes" },
  { key: "Maybe", label: "Maybe" },
  { key: "No", label: "No" },
];

const PREVIEWS = [
  { key: "ready", label: "Guest list loaded" },
  { key: "loading", label: "Loading" },
  { key: "empty", label: "No answers yet" },
  { key: "error", label: "Load failed" },
  { key: "denied", label: "Another organiser's event" },
];

const CSS = `
@keyframes obsIn { from { opacity: 0; transform: translateY(-4px); } to { opacity: 1; transform: none; } }
@keyframes obsPanel { from { opacity: 0; transform: scale(0.98); } to { opacity: 1; transform: none; } }
.obs-in { animation: obsIn 160ms ease-out both; }
.obs-panel { animation: obsPanel 140ms ease-out both; }
@media (prefers-reduced-motion: reduce) { .obs-in, .obs-panel { animation: none !important; } }
`;

export default function Screen() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const eventId = searchParams.get("id") ?? EVENT.id;
  const RULE = "2px solid " + brand.primaryColor;
  const [mode, setMode] = React.useState("ready");
  const [filter, setFilter] = React.useState("all");
  const [open, setOpen] = React.useState(true);
  const [confirming, setConfirming] = React.useState(false);
  const [deleting, setDeleting] = React.useState(false);
  const [deleted, setDeleted] = React.useState(false);
  const [deleteError, setDeleteError] = React.useState("");
  const [notice, setNotice] = React.useState("");
  const [rsvpBusy, setRsvpBusy] = React.useState(false);
  const [rsvpError, setRsvpError] = React.useState("");
  const cancelRef = React.useRef(null);

  // Closes or reopens RSVPs through the generated client (AC-031, AC-032); reopening
  // after the event's start time is refused by the API and shown instead of flipping.
  async function toggleRsvpStatus() {
    setRsvpBusy(true);
    setRsvpError("");
    const nextStatus = open ? "closed" : "open";
    const { data, error } = await api.PATCH("/events/{event_id}/rsvp-status", {
      params: { path: { event_id: eventId } },
      body: { status: nextStatus },
    });
    setRsvpBusy(false);
    if (error) {
      setRsvpError(
        typeof error === "object" && typeof error.detail === "string"
          ? error.detail
          : "RSVPs could not be updated.",
      );
      return;
    }
    setOpen(data.isOpen);
    setNotice(
      data.isOpen
        ? "RSVPs reopened. Guests can answer again."
        : "RSVPs closed. The guest page stopped accepting answers.",
    );
  }

  // Deletes the event through the generated client (AC-015); another organiser's
  // event is refused by the API (AC-016) and its message is shown instead of closing.
  async function confirmDelete() {
    setDeleting(true);
    const { error } = await api.DELETE("/events/{event_id}", {
      params: { path: { event_id: eventId } },
    });
    setDeleting(false);
    if (error) {
      setConfirming(false);
      setDeleteError(
        typeof error === "object" && typeof error.detail === "string"
          ? error.detail
          : "This event could not be deleted.",
      );
      return;
    }
    setConfirming(false);
    setDeleteError("");
    setDeleted(true);
  }

  React.useEffect(() => {
    if (mode !== "loading") return;
    const t = setTimeout(() => setMode("ready"), 700);
    return () => clearTimeout(t);
  }, [mode]);

  React.useEffect(() => {
    if (!confirming) return;
    const onKey = (e) => {
      if (e.key === "Escape") setConfirming(false);
    };
    window.addEventListener("keydown", onKey);
    if (cancelRef.current) cancelRef.current.focus();
    return () => window.removeEventListener("keydown", onKey);
  }, [confirming]);

  const data = mode === "empty" || mode === "loading" || mode === "error" ? [] : GUESTS;
  const counts = {
    all: data.length,
    Yes: data.filter((g) => g.response === "Yes").length,
    Maybe: data.filter((g) => g.response === "Maybe").length,
    No: data.filter((g) => g.response === "No").length,
  };
  const headcount = data
    .filter((g) => g.response === "Yes")
    .reduce((n, g) => n + 1 + g.extra_guests, 0);
  const left = Math.max(0, EVENT.capacity - headcount);
  const full = headcount >= EVENT.capacity;
  const known = mode === "ready" || mode === "empty";

  const rows = (filter === "all" ? data : data.filter((g) => g.response === filter)).map((g) => ({
    id: g.id,
    name: g.name,
    email: g.email,
    response: g.response,
    extras: g.response === "Yes" ? String(g.extra_guests) : "0",
    answered: g.answered,
  }));

  const label = "text-[11px] font-bold uppercase tracking-[0.14em]";
  const sub = { color: brand.neutralColor };
  const focus = "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2";

  if (deleted) {
    return (
      <div className="p-4 sm:p-6" style={{ fontFamily: brand.fontBody, color: brand.primaryColor }}>
        <div className="max-w-xl obs-in" style={{ border: RULE, borderRadius: brand.radius }}>
          <div className="px-5 py-5">
            <h1
              className="text-2xl font-bold tracking-tight"
              style={{ fontFamily: brand.fontHeading }}
            >
              Event deleted
            </h1>
            <p className="mt-3 text-[15px] leading-6">
              {EVENT.title} and all 8 answers to it have been removed. The public link no longer
              opens an event.
            </p>
            <div className="mt-5">
              <Button onClick={() => navigate("events")}>Back to my events</Button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div
      style={{
        fontFamily: brand.fontBody,
        color: brand.primaryColor,
        fontVariantNumeric: "tabular-nums",
      }}
    >
      <style>{CSS}</style>
      <div className="mx-auto max-w-6xl space-y-6 p-4 sm:p-6">
        <button
          type="button"
          onClick={() => navigate("events")}
          className={
            "inline-flex min-h-[44px] items-center gap-2 text-sm font-medium hover:underline " +
            focus
          }
          style={{ outlineColor: brand.accentColor }}
        >
          <ArrowLeft size={14} aria-hidden="true" /> My events
        </button>

        <header className="flex flex-wrap items-end justify-between gap-4">
          <div className="min-w-0">
            <h1
              className="text-[32px] font-bold leading-[1.1] tracking-tight"
              style={{ fontFamily: brand.fontHeading }}
            >
              {EVENT.title}
            </h1>
            <p className="mt-2 text-sm" style={sub}>
              Guest list as of 09:12 today. Organiser view, guest emails are never shown on the
              public page.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Button variant="secondary" onClick={() => navigate("event-form")}>
              <Edit size={14} aria-hidden="true" /> Edit event
            </Button>
            <Button variant="secondary" onClick={() => setConfirming(true)}>
              <Trash size={14} aria-hidden="true" /> Delete event
            </Button>
          </div>
        </header>

        {deleteError ? (
          <p
            role="alert"
            className="flex items-center gap-2 px-3 py-2 text-sm"
            style={{ border: "2px solid " + brand.accentColor, borderRadius: brand.radius }}
          >
            <AlertCircle size={14} aria-hidden="true" style={{ color: brand.accentColor }} />
            {deleteError}
          </p>
        ) : null}

        <dl
          className="grid grid-cols-1 gap-x-8 gap-y-4 py-4 sm:grid-cols-2 lg:grid-cols-4"
          style={{ borderTop: RULE, borderBottom: RULE }}
        >
          {[
            ["Date", EVENT.date],
            ["Start", EVENT.start + " (" + EVENT.timezone + ")"],
            ["Location", EVENT.location],
            ["Capacity", EVENT.capacity + " places"],
          ].map(([k, v]) => (
            <div key={k}>
              <dt className={label} style={sub}>
                {k}
              </dt>
              <dd className="mt-1 text-[15px] leading-6">{v}</dd>
            </div>
          ))}
        </dl>

        {mode === "denied" ? (
          <section
            className="obs-in max-w-2xl px-5 py-5"
            style={{ border: "2px solid " + brand.accentColor, borderRadius: brand.radius }}
          >
            <h2
              className="flex items-center gap-2 text-lg font-bold tracking-tight"
              style={{ fontFamily: brand.fontHeading }}
            >
              <AlertCircle size={18} aria-hidden="true" style={{ color: brand.accentColor }} /> This
              event is not yours
            </h2>
            <p className="mt-2 max-w-prose text-[15px] leading-6">
              Only the organiser who created an event can open its guest list or change it. Nothing
              about its guests is shown here. Ask the organiser to send you the public link if you
              want to answer as a guest.
            </p>
            <div className="mt-4">
              <Button onClick={() => navigate("events")}>Back to my events</Button>
            </div>
          </section>
        ) : (
          <>
            <section
              className="flex flex-wrap items-center gap-x-6 gap-y-3 px-4 py-3"
              style={{ border: RULE, borderRadius: brand.radius }}
            >
              <div className="min-w-0 flex-1">
                <h2 className={label} style={sub}>
                  Public link
                </h2>
                <p className="mt-1 truncate text-[15px] font-medium tracking-tight">{EVENT.link}</p>
              </div>
              <div className="flex items-center gap-2">
                <Button
                  variant="secondary"
                  onClick={() => {
                    try {
                      navigator.clipboard.writeText("https://" + EVENT.link);
                    } catch (e) {
                      // ignore: clipboard can be unavailable (e.g. insecure context); notice still shows
                    }
                    setNotice("Link copied. Anyone with it can answer the RSVP.");
                  }}
                >
                  <Check size={14} aria-hidden="true" /> Copy link
                </Button>
                <Button variant="secondary" onClick={() => navigate("public-event")}>
                  Open guest page
                </Button>
              </div>
            </section>

            <div className="grid gap-6 lg:grid-cols-[1.3fr_1fr]">
              <section className="px-5 py-5" style={{ border: RULE, borderRadius: brand.radius }}>
                <h2 className={label} style={sub}>
                  Headcount
                </h2>
                <p className="mt-2 flex items-baseline gap-2">
                  <span
                    className="text-[44px] font-bold leading-none tracking-tight"
                    style={{ fontFamily: brand.fontHeading }}
                  >
                    {known ? headcount : "--"}
                  </span>
                  <span className="text-[15px]" style={sub}>
                    of {EVENT.capacity} places taken
                  </span>
                </p>
                <div
                  role="img"
                  aria-label={
                    known
                      ? headcount + " of " + EVENT.capacity + " places taken, " + left + " left"
                      : "Headcount unavailable"
                  }
                  className="mt-4 flex gap-[2px]"
                >
                  {Array.from({ length: EVENT.capacity }).map((_, i) => (
                    <span
                      key={i}
                      className="h-7 flex-1"
                      style={
                        known && i < headcount
                          ? { backgroundColor: brand.primaryColor }
                          : { backgroundColor: brand.primaryColor, opacity: 0.13 }
                      }
                    />
                  ))}
                </div>
                <p className="mt-3 text-sm" style={sub}>
                  {!known
                    ? "Counts reappear when the guest list loads."
                    : full
                      ? "This event is full. New Yes answers are refused, No and Maybe are still accepted."
                      : "Yes answers plus their extra guests. " + left + " places left."}
                </p>
              </section>

              <section
                className="flex flex-col justify-between gap-4 px-5 py-5"
                style={{
                  border: open ? RULE : "2px solid " + brand.accentColor,
                  borderRadius: brand.radius,
                }}
              >
                <div>
                  <h2 className={label} style={sub}>
                    RSVP status
                  </h2>
                  <p
                    className="mt-2 flex items-center gap-2 text-xl font-bold tracking-tight"
                    style={{ fontFamily: brand.fontHeading }}
                  >
                    {open ? (
                      <>
                        <Check size={18} aria-hidden="true" /> Open for answers
                      </>
                    ) : (
                      <>
                        <X size={18} aria-hidden="true" style={{ color: brand.accentColor }} />{" "}
                        RSVPs are closed
                      </>
                    )}
                  </p>
                  <p className="mt-2 text-sm leading-6" style={sub}>
                    {open
                      ? "Guests with the link can answer and change their answer."
                      : 'The public page shows "RSVPs are closed". No new or changed answers are accepted.'}
                  </p>
                </div>
                <div>
                  <Button variant="secondary" disabled={rsvpBusy} onClick={toggleRsvpStatus}>
                    {open ? "Close RSVPs" : "Reopen RSVPs"}
                  </Button>
                  {rsvpError ? (
                    <p
                      role="alert"
                      className="mt-2 flex items-center gap-2 text-sm"
                      style={{ color: brand.accentColor }}
                    >
                      <AlertCircle size={14} aria-hidden="true" /> {rsvpError}
                    </p>
                  ) : null}
                </div>
              </section>
            </div>

            <div aria-live="polite" className="min-h-[24px]">
              {notice ? (
                <p
                  className="obs-in inline-flex items-center gap-2 px-3 py-2 text-sm"
                  style={{ border: RULE, borderRadius: brand.radius }}
                >
                  <CheckCircle size={14} aria-hidden="true" /> {notice}
                </p>
              ) : null}
            </div>

            <section className="space-y-4">
              <div className="flex flex-wrap items-end justify-between gap-4">
                <div>
                  <h2
                    className="text-2xl font-bold tracking-tight"
                    style={{ fontFamily: brand.fontHeading }}
                  >
                    Guest list
                  </h2>
                  <p className="mt-1 text-sm" style={sub}>
                    {known ? counts.all + " answers, newest first" : "Answers for this event only"}
                  </p>
                </div>
                <Button
                  disabled={!known || counts.all === 0}
                  onClick={() =>
                    setNotice(
                      "Downloaded winter-supper-guests.csv with " + counts.all + " answers.",
                    )
                  }
                >
                  <Download size={14} aria-hidden="true" /> Download CSV
                </Button>
              </div>

              <div
                role="group"
                aria-label="Filter guests by response"
                className="flex flex-wrap gap-0"
                style={{ border: RULE, borderRadius: brand.radius, width: "fit-content" }}
              >
                {FILTERS.map((f, i) => {
                  const on = filter === f.key;
                  return (
                    <button
                      key={f.key}
                      type="button"
                      aria-pressed={on}
                      onClick={() => setFilter(f.key)}
                      className={
                        "min-h-[44px] px-4 text-sm font-medium transition-colors duration-150 " +
                        focus
                      }
                      style={{
                        outlineColor: brand.accentColor,
                        borderLeft: i === 0 ? "none" : RULE,
                        backgroundColor: on ? brand.primaryColor : brand.backgroundColor,
                        color: on ? brand.backgroundColor : brand.primaryColor,
                      }}
                    >
                      {f.label}{" "}
                      <span className="ml-1 opacity-70">{known ? counts[f.key] : "--"}</span>
                    </button>
                  );
                })}
              </div>

              <DataTable
                columns={COLUMNS}
                rows={rows}
                searchKeys={["name", "email"]}
                pageSize={8}
                state={mode === "ready" ? (rows.length === 0 ? "empty" : "ready") : mode}
                emptyText={
                  counts.all === 0
                    ? "No answers yet. Copy the public link above and send it to your guests."
                    : "No " + filter.toLowerCase() + " answers. Try another response filter."
                }
              />
              {mode === "error" ? (
                <p className="flex items-center gap-2 text-sm">
                  <AlertCircle size={14} aria-hidden="true" style={{ color: brand.accentColor }} />
                  The guest list did not load. Your event and its answers are safe.
                  <Button size="sm" variant="secondary" onClick={() => setMode("loading")}>
                    Try again
                  </Button>
                </p>
              ) : null}
            </section>
          </>
        )}

        <div className="pt-2">
          <Separator />
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2 pt-3 text-xs" style={sub}>
            <span className={label}>Preview state</span>
            {PREVIEWS.map((p) => (
              <button
                key={p.key}
                type="button"
                onClick={() => {
                  setMode(p.key);
                  setNotice("");
                }}
                className={"underline underline-offset-2 " + focus}
                style={{
                  outlineColor: brand.accentColor,
                  fontWeight: mode === p.key ? 700 : 400,
                  color: brand.primaryColor,
                }}
              >
                {p.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {confirming ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div
            className="absolute inset-0"
            style={{ backgroundColor: brand.primaryColor, opacity: 0.45 }}
            onClick={() => setConfirming(false)}
          />
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="del-title"
            className="obs-panel relative w-full max-w-md px-5 py-5"
            style={{
              backgroundColor: brand.backgroundColor,
              border: "2px solid " + brand.accentColor,
              borderRadius: brand.radius,
            }}
          >
            <h2
              id="del-title"
              className="text-xl font-bold tracking-tight"
              style={{ fontFamily: brand.fontHeading }}
            >
              Delete {EVENT.title}?
            </h2>
            <p className="mt-3 text-[15px] leading-6">
              This removes the event, its public link and all {GUESTS.length} answers with the
              guests' names and emails. It cannot be undone.
            </p>
            <div className="mt-5 flex flex-wrap justify-end gap-2">
              <Button ref={cancelRef} variant="secondary" onClick={() => setConfirming(false)}>
                Keep event
              </Button>
              <button
                type="button"
                disabled={deleting}
                onClick={confirmDelete}
                className={"min-h-[44px] px-4 text-sm font-bold " + focus}
                style={{
                  backgroundColor: brand.accentColor,
                  color: brand.backgroundColor,
                  borderRadius: brand.radius,
                  outlineColor: brand.primaryColor,
                  opacity: deleting ? 0.6 : 1,
                }}
              >
                {deleting ? "Deleting…" : "Delete event"}
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
