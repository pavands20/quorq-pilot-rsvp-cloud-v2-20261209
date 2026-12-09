// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.
/* eslint-disable @typescript-eslint/no-unused-vars */
import React from "react";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate, toPath } from "@/lib/navigate";
import { api } from "@/api/client";
import { clearSessionToken } from "@/lib/api";
import { useNavigate as useRouterNavigate } from "react-router-dom";

const { Button, Input, Label, Table, THead, TBody, TR, TH, TD, Tabs, Stat, Empty } = UI;

const { Search, Bell, Filter } = Icons;

// My Events: the organiser's own events, upcoming first, with Yes/No/Maybe counts.
const CLUB = "Southwark Harriers";
const ORGANISER_EMAIL = "mara.ostergaard@southwarkharriers.org";
const NOW = Date.parse("2026-12-09T11:30:00Z");

const EVENTS = [
  {
    id: "ev_q7Xk2",
    title: "Beginners' 5k intro run",
    location: "Dulwich Park, café entrance",
    start_at: "2026-12-13T09:30:00Z",
    dateLabel: "Sun 13 Dec 2026",
    timeLabel: "09:30",
    tzLabel: "GMT",
    capacity: 25,
    rsvps_closed: false,
    yes: 19,
    no: 1,
    maybe: 5,
    extras: 2,
  },
  {
    id: "ev_m4Tz9",
    title: "Tuesday track: 400m reps",
    location: "Ladywell Arena, Lewisham",
    start_at: "2026-12-15T19:00:00Z",
    dateLabel: "Tue 15 Dec 2026",
    timeLabel: "19:00",
    tzLabel: "GMT",
    capacity: 40,
    rsvps_closed: false,
    yes: 27,
    no: 4,
    maybe: 6,
    extras: 0,
  },
  {
    id: "ev_b9Lp3",
    title: "Committee meeting: 2027 race calendar",
    location: "Rose & Crown, back room",
    start_at: "2026-12-16T18:30:00Z",
    dateLabel: "Wed 16 Dec 2026",
    timeLabel: "18:30",
    tzLabel: "GMT",
    capacity: 12,
    rsvps_closed: true,
    yes: 9,
    no: 2,
    maybe: 0,
    extras: 0,
  },
  {
    id: "ev_d2Vn8",
    title: "Club Christmas dinner",
    location: "The Gipsy Hill Tavern, upstairs",
    start_at: "2026-12-19T19:30:00Z",
    dateLabel: "Sat 19 Dec 2026",
    timeLabel: "19:30",
    tzLabel: "GMT",
    capacity: 60,
    rsvps_closed: false,
    yes: 48,
    no: 6,
    maybe: 3,
    extras: 12,
  },
  {
    id: "ev_k5Rw1",
    title: "New Year's Day parkrun meetup",
    location: "Peckham Rye Common, bandstand",
    start_at: "2027-01-01T08:45:00Z",
    dateLabel: "Fri 1 Jan 2027",
    timeLabel: "08:45",
    tzLabel: "GMT",
    capacity: null,
    rsvps_closed: false,
    yes: 12,
    no: 0,
    maybe: 9,
    extras: 4,
  },
  {
    id: "ev_t3Yh6",
    title: "Winter handicap, race 3",
    location: "Hilly Fields, top gate",
    start_at: "2026-12-06T10:00:00Z",
    dateLabel: "Sun 6 Dec 2026",
    timeLabel: "10:00",
    tzLabel: "GMT",
    capacity: 50,
    rsvps_closed: false,
    yes: 41,
    no: 7,
    maybe: 2,
    extras: 3,
  },
  {
    id: "ev_z8Cq4",
    title: "Kit collection evening",
    location: "Clubhouse, Brockley Road",
    start_at: "2026-11-27T18:00:00Z",
    dateLabel: "Thu 27 Nov 2026",
    timeLabel: "18:00",
    tzLabel: "GMT",
    capacity: null,
    rsvps_closed: true,
    yes: 33,
    no: 5,
    maybe: 11,
    extras: 0,
  },
  {
    id: "ev_r6Jd5",
    title: "Autumn awards night",
    location: "Bell Green Social Club",
    start_at: "2026-11-14T19:00:00Z",
    dateLabel: "Sat 14 Nov 2026",
    timeLabel: "19:00",
    tzLabel: "GMT",
    capacity: 90,
    rsvps_closed: false,
    yes: 76,
    no: 9,
    maybe: 4,
    extras: 10,
  },
];

export default function Screen() {
  const navigate = useNavigate();
  const routerNavigate = useRouterNavigate();
  // Opens the Event Form in edit mode for this row's own event (AC-012); a route
  // param keeps this a plain link rather than a new navigation convention.
  const editEvent = (row) =>
    routerNavigate(`${toPath("event-form")}?id=${encodeURIComponent(row.id)}`);
  const openEvent = (row) =>
    routerNavigate(`${toPath("event-detail")}?id=${encodeURIComponent(row.id)}`);
  const ink = brand.primaryColor;
  const grey = brand.neutralColor;
  const accent = brand.accentColor;
  const hair = "rgba(17,17,17,0.16)";

  const [events, setEvents] = React.useState(EVENTS);
  const [tab, setTab] = React.useState("upcoming");
  const [query, setQuery] = React.useState("");
  const [confirmId, setConfirmId] = React.useState(null);
  const [deletingId, setDeletingId] = React.useState(null);
  const [deleteError, setDeleteError] = React.useState(null);
  const [notice, setNotice] = React.useState(null);
  const [loadState, setLoadState] = React.useState("ready"); // ready | loading | stale
  const [synced, setSynced] = React.useState("4 min ago");
  const [signingOut, setSigningOut] = React.useState(false);
  const attempts = React.useRef(0);
  const timer = React.useRef(null);
  const confirmRef = React.useRef(null);

  async function signOut() {
    setSigningOut(true);
    // The session ends either way (AC-006): if the server call fails, the
    // organiser still loses their local token and must sign in again.
    await api.POST("/auth/signout", {});
    clearSessionToken();
    navigate("sign-in");
  }

  React.useEffect(() => () => clearTimeout(timer.current), []);
  React.useEffect(() => {
    if (confirmId && confirmRef.current) confirmRef.current.focus();
  }, [confirmId]);

  function reload() {
    attempts.current += 1;
    const fails = attempts.current === 2;
    setLoadState("loading");
    clearTimeout(timer.current);
    timer.current = setTimeout(() => {
      setLoadState(fails ? "stale" : "ready");
      if (!fails) setSynced("just now");
    }, 750);
  }

  const rows = events.map((e) => {
    const past = Date.parse(e.start_at) < NOW;
    const head = e.yes + e.extras;
    const full = e.capacity != null && head >= e.capacity;
    let status = { key: "open", label: "Open", Icon: Icons.Check };
    if (past) status = { key: "started", label: "Started", Icon: Icons.Clock };
    else if (e.rsvps_closed) status = { key: "closed", label: "Closed", Icon: Icons.X };
    else if (full) status = { key: "full", label: "Full", Icon: Icons.AlertCircle };
    return { ...e, past, head, full, status, when: Date.parse(e.start_at) };
  });

  const upcoming = rows.filter((r) => !r.past).sort((a, b) => a.when - b.when);
  const pastRows = rows.filter((r) => r.past).sort((a, b) => b.when - a.when);
  const ordered =
    tab === "upcoming" ? upcoming : tab === "past" ? pastRows : upcoming.concat(pastRows);
  const q = query.trim().toLowerCase();
  const visible = q
    ? ordered.filter((r) => (r.title + " " + r.location).toLowerCase().includes(q))
    : ordered;

  const seats = upcoming.reduce((n, r) => n + r.head, 0);
  const maybes = upcoming.reduce((n, r) => n + r.maybe, 0);
  const next = upcoming[0];

  // Deletes through the generated client (AC-015); an event owned by another
  // organiser is refused by the API (AC-016), so the list keeps it and shows why.
  async function remove(row) {
    setDeletingId(row.id);
    setDeleteError(null);
    const { error } = await api.DELETE("/events/{event_id}", {
      params: { path: { event_id: row.id } },
    });
    setDeletingId(null);
    setConfirmId(null);
    if (error) {
      setDeleteError({
        title: row.title,
        message:
          typeof error === "object" && typeof error.detail === "string"
            ? error.detail
            : "This event could not be deleted.",
      });
      return;
    }
    setEvents((list) => list.filter((e) => e.id !== row.id));
    setNotice({ title: row.title, rsvps: row.yes + row.no + row.maybe });
  }

  const css = `
    .obs *:focus-visible { outline: 2px solid ${accent}; outline-offset: 2px; }
    @keyframes obs-in { from { opacity: 0; transform: translateY(-4px); } to { opacity: 1; transform: none; } }
    .obs-in { animation: obs-in .18s ease-out both; }
    @keyframes obs-pulse { 0%,100% { opacity: .32 } 50% { opacity: .12 } }
    .obs-skel { animation: obs-pulse 1.3s ease-in-out infinite; }
    .obs-row:hover { background: rgba(17,17,17,0.035); }
    @media (prefers-reduced-motion: reduce) { .obs-in, .obs-skel { animation: none; } }
  `;

  const label = "text-xs uppercase tracking-[0.14em]";
  const btnBase =
    "inline-flex items-center justify-center gap-2 border-2 px-3 min-h-[44px] text-sm font-medium transition-colors duration-150";

  const statusTone = (key) =>
    key === "full"
      ? { color: accent, borderColor: accent }
      : key === "open"
        ? { color: ink, borderColor: ink }
        : { color: grey, borderColor: hair };

  const Th = ({ children, className = "", align = "left" }) => (
    <TH
      scope="col"
      className={`${label} py-2 px-3 font-semibold ${align === "right" ? "text-right" : "text-left"} ${className}`}
      style={{ color: grey }}
    >
      {children}
    </TH>
  );

  return (
    <div
      className="obs min-h-full bg-white"
      style={{ backgroundColor: brand.backgroundColor, fontFamily: brand.fontBody, color: ink }}
    >
      <style>{css}</style>

      <div className="mx-auto w-full max-w-6xl px-4 py-6 md:px-8 md:py-8">
        {/* Page header */}
        <header className="border-b-2 pb-6" style={{ borderColor: ink }}>
          <div className="flex flex-col gap-6 md:flex-row md:items-end md:justify-between">
            <div>
              <p className={label} style={{ color: grey }}>
                {CLUB}
              </p>
              <h1 className="mt-2 text-[32px] font-bold leading-none tracking-tight md:text-[38px]">
                My events
              </h1>
              <p className="mt-3 max-w-xl text-sm leading-relaxed" style={{ color: grey }}>
                Signed in as {ORGANISER_EMAIL}. Only events you created appear here, and guest
                emails stay on your guest lists.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <Button
                type="button"
                className={`${btnBase} bg-white`}
                style={{ borderColor: ink, color: ink, borderRadius: brand.radius }}
                onClick={signOut}
                disabled={signingOut}
              >
                <Icons.User className="h-4 w-4" aria-hidden="true" />
                Sign out
              </Button>
              <Button
                type="button"
                className={`${btnBase} font-semibold hover:opacity-90`}
                style={{
                  backgroundColor: ink,
                  borderColor: ink,
                  color: "#ffffff",
                  borderRadius: brand.radius,
                }}
                onClick={() => navigate("event-form")}
              >
                <Icons.Plus className="h-4 w-4" aria-hidden="true" />
                New event
              </Button>
            </div>
          </div>
        </header>

        {/* Metric strip */}
        <section
          aria-label="Summary of upcoming events"
          className="mt-6 border-2 tabular-nums"
          style={{ borderColor: ink, borderRadius: brand.radius }}
        >
          <div
            className="grid grid-cols-1 divide-y-2 sm:grid-cols-3 sm:divide-x-2 sm:divide-y-0"
            style={{ borderColor: ink }}
          >
            <Stat
              className="p-4"
              label="Upcoming events"
              value={String(upcoming.length)}
              hint={`${pastRows.length} past`}
            />
            <Stat
              className="p-4"
              label="Heads confirmed"
              value={String(seats)}
              hint="Yes answers plus extra guests"
            />
            <Stat
              className="p-4"
              label="Maybes to chase"
              value={String(maybes)}
              hint={next ? `Next: ${next.dateLabel}` : "Nothing scheduled"}
            />
          </div>
        </section>

        {/* Deleted confirmation */}
        {notice && (
          <div
            role="status"
            className="obs-in mt-6 flex items-start gap-3 border-2 px-4 py-3"
            style={{ borderColor: ink, borderRadius: brand.radius }}
          >
            <Icons.CheckCircle className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
            <p className="flex-1 text-sm leading-relaxed">
              Deleted <span className="font-semibold">{notice.title}</span>. Its public link no
              longer opens, and <span className="tabular-nums">{notice.rsvps}</span> RSVPs were
              removed with it.
            </p>
            <button
              type="button"
              onClick={() => setNotice(null)}
              aria-label="Dismiss this message"
              className="shrink-0 p-1"
              style={{ color: grey }}
            >
              <Icons.X className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        )}

        {/* Deletion refused */}
        {deleteError && (
          <div
            role="alert"
            className="obs-in mt-6 flex items-start gap-3 border-2 border-l-[6px] px-4 py-3"
            style={{ borderColor: hair, borderLeftColor: accent, borderRadius: brand.radius }}
          >
            <Icons.AlertCircle
              className="mt-0.5 h-5 w-5 shrink-0"
              aria-hidden="true"
              style={{ color: accent }}
            />
            <p className="flex-1 text-sm leading-relaxed">
              <span className="font-semibold">{deleteError.title}</span> was not deleted:{" "}
              {deleteError.message}
            </p>
            <button
              type="button"
              onClick={() => setDeleteError(null)}
              aria-label="Dismiss this message"
              className="shrink-0 p-1"
              style={{ color: grey }}
            >
              <Icons.X className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        )}

        {/* Stale / failed reload */}
        {loadState === "stale" && (
          <div
            role="alert"
            className="obs-in mt-6 flex flex-col gap-3 border-2 border-l-[6px] px-4 py-3 sm:flex-row sm:items-center sm:justify-between"
            style={{ borderColor: hair, borderLeftColor: accent, borderRadius: brand.radius }}
          >
            <p className="text-sm leading-relaxed">
              <span className="font-semibold" style={{ color: accent }}>
                Reload did not finish.
              </span>{" "}
              <span style={{ color: grey }}>
                The events service did not answer. You are still signed in and this list is the one
                loaded {synced}.
              </span>
            </p>
            <Button
              type="button"
              className={`${btnBase} shrink-0 bg-white`}
              style={{ borderColor: ink, color: ink, borderRadius: brand.radius }}
              onClick={reload}
            >
              Try again
            </Button>
          </div>
        )}

        {/* Filters */}
        <section className="mt-8">
          <h2 className="sr-only">Filter your events</h2>
          <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
            <Tabs
              active={tab}
              onChange={setTab}
              tabs={[
                { key: "upcoming", label: `Upcoming (${upcoming.length})` },
                { key: "past", label: `Past (${pastRows.length})` },
                { key: "all", label: `All (${rows.length})` },
              ]}
            />
            <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
              <div className="w-full sm:w-72">
                <Label htmlFor="event-search" className={`${label} block`} style={{ color: grey }}>
                  Search your events
                </Label>
                <div className="relative mt-1.5">
                  <Icons.Search
                    className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2"
                    aria-hidden="true"
                    style={{ color: grey }}
                  />
                  <Input
                    id="event-search"
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    placeholder="Title or location"
                    className="h-11 w-full border-2 bg-white pl-9 pr-9 text-sm"
                    style={{ borderColor: ink, borderRadius: brand.radius, color: ink }}
                  />
                  {query && (
                    <button
                      type="button"
                      onClick={() => setQuery("")}
                      aria-label="Clear the search"
                      className="absolute right-2 top-1/2 -translate-y-1/2 p-1"
                      style={{ color: grey }}
                    >
                      <Icons.X className="h-4 w-4" aria-hidden="true" />
                    </button>
                  )}
                </div>
              </div>
              <Button
                type="button"
                className={`${btnBase} bg-white`}
                style={{ borderColor: hair, color: grey, borderRadius: brand.radius }}
                onClick={reload}
                disabled={loadState === "loading"}
              >
                {loadState === "loading" ? "Reloading" : `Synced ${synced}`}
              </Button>
            </div>
          </div>
        </section>

        {/* Table */}
        <section
          className="mt-4 border-2 tabular-nums"
          style={{
            borderColor: ink,
            borderRadius: brand.radius,
            fontVariantNumeric: "tabular-nums",
          }}
          onKeyDown={(e) => {
            if (e.key === "Escape" && confirmId) setConfirmId(null);
          }}
        >
          <h2 className="sr-only">
            {tab === "past" ? "Past events" : tab === "upcoming" ? "Upcoming events" : "All events"}
          </h2>

          {loadState === "loading" ? (
            <div className="p-3">
              {[0, 1, 2, 3, 4].map((i) => (
                <div
                  key={i}
                  className="flex items-center gap-4 border-b py-4 last:border-b-0"
                  style={{ borderColor: hair }}
                >
                  <div className="obs-skel h-3 w-28" style={{ backgroundColor: ink }} />
                  <div className="obs-skel h-3 flex-1" style={{ backgroundColor: ink }} />
                  <div
                    className="obs-skel hidden h-3 w-20 sm:block"
                    style={{ backgroundColor: ink }}
                  />
                  <div className="obs-skel h-3 w-16" style={{ backgroundColor: ink }} />
                </div>
              ))}
              <p className="px-1 pb-2 pt-3 text-sm" style={{ color: grey }}>
                Fetching your events and their RSVP counts.
              </p>
            </div>
          ) : visible.length === 0 ? (
            <div className="p-8">
              {events.length === 0 ? (
                <Empty
                  title="No events yet"
                  description="Create an event, share its private link, and every Yes, No and Maybe lands back on this page."
                  action={
                    <Button
                      type="button"
                      className={`${btnBase} font-semibold`}
                      style={{
                        backgroundColor: ink,
                        borderColor: ink,
                        color: "#ffffff",
                        borderRadius: brand.radius,
                      }}
                      onClick={() => navigate("event-form")}
                    >
                      Create your first event
                    </Button>
                  }
                />
              ) : q ? (
                <Empty
                  title={`Nothing matches "${query.trim()}"`}
                  description={`No event title or location contains those words. You have ${rows.length} events in total.`}
                  action={
                    <Button
                      type="button"
                      className={`${btnBase} bg-white`}
                      style={{ borderColor: ink, color: ink, borderRadius: brand.radius }}
                      onClick={() => setQuery("")}
                    >
                      Clear the search
                    </Button>
                  }
                />
              ) : tab === "past" ? (
                <Empty
                  title="No events have finished yet"
                  description="Once an event's start time passes, it moves here and its RSVPs close by themselves."
                  action={
                    <Button
                      type="button"
                      className={`${btnBase} bg-white`}
                      style={{ borderColor: ink, color: ink, borderRadius: brand.radius }}
                      onClick={() => setTab("upcoming")}
                    >
                      See upcoming events
                    </Button>
                  }
                />
              ) : (
                <Empty
                  title="Nothing coming up"
                  description="Your past events are still here, but there is nothing scheduled ahead. Plan the next one."
                  action={
                    <Button
                      type="button"
                      className={`${btnBase} font-semibold`}
                      style={{
                        backgroundColor: ink,
                        borderColor: ink,
                        color: "#ffffff",
                        borderRadius: brand.radius,
                      }}
                      onClick={() => navigate("event-form")}
                    >
                      New event
                    </Button>
                  }
                />
              )}
            </div>
          ) : (
            <Table className="w-full text-sm">
              <THead>
                <TR className="border-b-2" style={{ borderColor: ink }}>
                  <Th className="hidden md:table-cell">Date</Th>
                  <Th>Event</Th>
                  <Th className="hidden sm:table-cell" align="right">
                    Yes / No / Maybe
                  </Th>
                  <Th className="hidden lg:table-cell">Headcount</Th>
                  <Th>RSVPs</Th>
                  <Th align="right">
                    <span className="sr-only">Actions</span>
                  </Th>
                </TR>
              </THead>
              <TBody>
                {visible.map((row) => {
                  const tone = statusTone(row.status.key);
                  const pct = row.capacity
                    ? Math.min(100, Math.round((row.head / row.capacity) * 100))
                    : 0;
                  return (
                    <React.Fragment key={row.id}>
                      <TR
                        className="obs-row border-b align-top transition-colors duration-150"
                        style={{ borderColor: hair }}
                      >
                        <TD
                          className="hidden whitespace-nowrap px-3 py-3 md:table-cell"
                          style={{ color: grey }}
                        >
                          <span className="block font-medium" style={{ color: ink }}>
                            {row.dateLabel}
                          </span>
                          <span className="block text-xs">
                            {row.timeLabel} {row.tzLabel}
                          </span>
                        </TD>
                        <TD className="px-3 py-3">
                          <button
                            type="button"
                            onClick={() => openEvent(row)}
                            className="text-left text-[15px] font-semibold leading-snug underline-offset-4 hover:underline"
                            style={{ color: ink }}
                          >
                            {row.title}
                          </button>
                          <p className="mt-0.5 text-xs" style={{ color: grey }}>
                            {row.location}
                          </p>
                          <p className="mt-1 text-xs md:hidden" style={{ color: grey }}>
                            {row.dateLabel}, {row.timeLabel} {row.tzLabel} · {row.yes} yes /{" "}
                            {row.no} no / {row.maybe} maybe
                          </p>
                        </TD>
                        <TD className="hidden whitespace-nowrap px-3 py-3 text-right sm:table-cell">
                          <span className="font-semibold">{row.yes}</span>
                          <span style={{ color: grey }}>
                            {" "}
                            / {row.no} / {row.maybe}
                          </span>
                        </TD>
                        <TD className="hidden px-3 py-3 lg:table-cell">
                          <span className="whitespace-nowrap">
                            {row.head}
                            {row.capacity ? ` of ${row.capacity}` : ""}
                          </span>
                          {row.capacity ? (
                            <span
                              className="mt-1.5 block h-2 w-20 border-2"
                              style={{ borderColor: row.full ? accent : ink }}
                              aria-hidden="true"
                            >
                              <span
                                className="block h-full"
                                style={{
                                  width: pct + "%",
                                  backgroundColor: row.full ? accent : ink,
                                }}
                              />
                            </span>
                          ) : (
                            <span className="mt-1 block text-xs" style={{ color: grey }}>
                              No limit
                            </span>
                          )}
                        </TD>
                        <TD className="px-3 py-3">
                          <span
                            className={`inline-flex items-center gap-1.5 border-2 px-2 py-1 ${label} font-semibold`}
                            style={{ ...tone, borderRadius: brand.radius }}
                          >
                            <row.status.Icon className="h-3.5 w-3.5" aria-hidden="true" />
                            {row.status.label}
                          </span>
                        </TD>
                        <TD className="px-3 py-3">
                          <div className="flex items-center justify-end gap-2">
                            <Button
                              type="button"
                              className={`${btnBase} bg-white`}
                              style={{ borderColor: ink, color: ink, borderRadius: brand.radius }}
                              onClick={() => openEvent(row)}
                            >
                              Open
                              <Icons.ChevronRight className="h-4 w-4" aria-hidden="true" />
                            </Button>
                            <Button
                              type="button"
                              className={`${btnBase} bg-white`}
                              style={{ borderColor: ink, color: ink, borderRadius: brand.radius }}
                              onClick={() => editEvent(row)}
                            >
                              <Icons.Edit className="h-4 w-4" aria-hidden="true" />
                              <span className="sr-only sm:not-sr-only">Edit</span>
                            </Button>
                            <Button
                              type="button"
                              className={`${btnBase} bg-white`}
                              style={{ borderColor: hair, color: grey, borderRadius: brand.radius }}
                              onClick={() => setConfirmId(row.id)}
                              aria-expanded={confirmId === row.id}
                            >
                              <Icons.Trash className="h-4 w-4" aria-hidden="true" />
                              <span className="sr-only sm:not-sr-only">Delete</span>
                            </Button>
                          </div>
                        </TD>
                      </TR>

                      {confirmId === row.id && (
                        <TR className="obs-in border-b" style={{ borderColor: hair }}>
                          <TD colSpan={6} className="px-3 py-4">
                            <div
                              className="flex flex-col gap-4 border-2 border-l-[6px] px-4 py-3 md:flex-row md:items-center md:justify-between"
                              style={{
                                borderColor: hair,
                                borderLeftColor: accent,
                                borderRadius: brand.radius,
                              }}
                            >
                              <p className="max-w-2xl text-sm leading-relaxed">
                                <span className="font-semibold">Delete "{row.title}"?</span>{" "}
                                <span style={{ color: grey }}>
                                  This permanently removes the event, its public link and all{" "}
                                  <span className="tabular-nums">
                                    {row.yes + row.no + row.maybe}
                                  </span>{" "}
                                  RSVPs with the guest names and emails. It cannot be undone.
                                </span>
                              </p>
                              <div className="flex shrink-0 items-center gap-2">
                                <Button
                                  type="button"
                                  ref={confirmRef}
                                  className={`${btnBase} bg-white`}
                                  style={{
                                    borderColor: ink,
                                    color: ink,
                                    borderRadius: brand.radius,
                                  }}
                                  onClick={() => setConfirmId(null)}
                                >
                                  Keep event
                                </Button>
                                <Button
                                  type="button"
                                  disabled={deletingId === row.id}
                                  className={`${btnBase} font-semibold hover:opacity-90`}
                                  style={{
                                    backgroundColor: accent,
                                    borderColor: accent,
                                    color: "#ffffff",
                                    borderRadius: brand.radius,
                                    opacity: deletingId === row.id ? 0.6 : 1,
                                  }}
                                  onClick={() => remove(row)}
                                >
                                  {deletingId === row.id ? "Deleting…" : "Delete event and RSVPs"}
                                </Button>
                              </div>
                            </div>
                          </TD>
                        </TR>
                      )}
                    </React.Fragment>
                  );
                })}
              </TBody>
            </Table>
          )}
        </section>

        <p className="mt-4 text-xs leading-relaxed" style={{ color: grey }}>
          Times are shown in each event's own timezone. RSVPs close by themselves once an event has
          started.
        </p>
      </div>
    </div>
  );
}
