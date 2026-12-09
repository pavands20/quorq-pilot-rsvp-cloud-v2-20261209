// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.
/* eslint-disable @typescript-eslint/no-unused-vars */
import React from "react";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";

const { Button, Input, Textarea, Label, Select, Badge, Empty } = UI;

const { Home, Calendar, Clock, Edit, ArrowLeft, AlertCircle, CheckCircle } = Icons;

const SESSION = { organiser_id: "org_41d", email: "ravi.menon@nottsbadminton.org" };

const EVENT = {
  id: "evt_8d2f",
  organiser_id: "org_41d",
  public_token: "k7m2-xq9f-rb41",
  title: "Thursday night badminton, week 12",
  description:
    "Six courts booked from 19:30 to 21:30. Bring a dark and a light shirt for the mixed doubles ladder. Shuttles are provided, rackets are not. We finish at the Crown on Middle Street afterwards.",
  location: "Beeston Leisure Centre, courts 3 to 8, Nottingham NG9 2JJ",
  date: "2027-01-14",
  time: "19:30",
  timezone: "Europe/London",
  capacity: "24",
  updated_at: "Mon 8 Dec 2026, 20:14",
};

const TIMEZONES = [
  { value: "Europe/London", label: "Europe/London (GMT)" },
  { value: "Europe/Dublin", label: "Europe/Dublin (GMT)" },
  { value: "Europe/Berlin", label: "Europe/Berlin (CET)" },
  { value: "Europe/Madrid", label: "Europe/Madrid (CET)" },
  { value: "America/New_York", label: "America/New York (EST)" },
  { value: "America/Los_Angeles", label: "America/Los Angeles (PST)" },
  { value: "Asia/Singapore", label: "Asia/Singapore (SGT)" },
  { value: "Australia/Sydney", label: "Australia/Sydney (AEDT)" },
];

const MAX = { title: 120, description: 2000, location: 200 };

const LABELS = {
  title: "Title",
  description: "Description",
  location: "Location",
  date: "Date",
  time: "Start time",
  capacity: "Capacity",
};

const Field = ({ id, label, hint, error, count, max, children }) => (
  <div className="space-y-2">
    <div className="flex items-baseline justify-between gap-4">
      <Label
        htmlFor={id}
        className="text-xs font-bold uppercase"
        style={{ letterSpacing: "0.1em", color: brand.primaryColor }}
      >
        {label}
      </Label>
      {typeof count === "number" ? (
        <span
          className="text-xs"
          style={{
            fontVariantNumeric: "tabular-nums",
            color: count > max ? brand.accentColor : brand.neutralColor,
            fontWeight: count > max ? 700 : 400,
          }}
        >
          {count}/{max}
        </span>
      ) : null}
    </div>
    {hint ? (
      <p className="text-xs leading-relaxed" style={{ color: brand.neutralColor }}>
        {hint}
      </p>
    ) : null}
    {children}
    {error ? (
      <p
        id={id + "-err"}
        className="ef-in flex items-start gap-1.5 text-xs font-bold"
        style={{ color: brand.accentColor }}
      >
        <AlertCircle size={13} aria-hidden="true" className="mt-px shrink-0" />
        <span>{error}</span>
      </p>
    ) : null}
  </div>
);

export default function Screen() {
  const navigate = useNavigate();
  const base = {
    title: EVENT.title,
    description: EVENT.description,
    location: EVENT.location,
    date: EVENT.date,
    time: EVENT.time,
    timezone: EVENT.timezone,
    capacity: EVENT.capacity,
  };

  const [phase, setPhase] = React.useState("loading");
  const [values, setValues] = React.useState(base);
  const [saved, setSaved] = React.useState(base);
  const [errors, setErrors] = React.useState({});
  const [saving, setSaving] = React.useState(false);
  const [done, setDone] = React.useState(false);
  const [confirmDiscard, setConfirmDiscard] = React.useState(false);
  const timers = React.useRef([]);

  React.useEffect(() => {
    const t = setTimeout(() => setPhase("ready"), 450);
    timers.current.push(t);
    return () => timers.current.forEach(clearTimeout);
  }, []);

  React.useEffect(() => {
    if (!confirmDiscard) return;
    const onKey = (e) => {
      if (e.key === "Escape") setConfirmDiscard(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [confirmDiscard]);

  const ink = brand.primaryColor;
  const mute = brand.neutralColor;
  const accent = brand.accentColor;
  const dirty = JSON.stringify(values) !== JSON.stringify(saved);

  const set = (key, value) => {
    setValues((v) => ({ ...v, [key]: value }));
    setErrors((e) => {
      if (!e[key]) return e;
      const next = { ...e };
      delete next[key];
      return next;
    });
    setDone(false);
  };

  const validate = (v) => {
    const e = {};
    const title = v.title.trim();
    if (!title) e.title = "Enter a title so guests know what they are answering.";
    else if (title.length > MAX.title)
      e.title = "Title is " + title.length + " characters. Keep it to 120 or fewer.";
    if (v.description.length > MAX.description)
      e.description =
        "Description is " + v.description.length + " characters. Keep it to 2000 or fewer.";
    const loc = v.location.trim();
    if (!loc) e.location = "Enter where the event takes place.";
    else if (loc.length > MAX.location)
      e.location = "Location is " + loc.length + " characters. Keep it to 200 or fewer.";
    if (!v.date) e.date = "Choose the event date.";
    if (!v.time) e.time = "Choose the start time.";
    if (v.date && v.time) {
      const when = new Date(v.date + "T" + v.time);
      if (!isNaN(when) && when.getTime() <= Date.now())
        e.date =
          "That start time has already passed in " + v.timezone + ". Pick a future date and time.";
    }
    const cap = v.capacity.trim();
    if (cap !== "") {
      const n = Number(cap);
      if (!/^\d+$/.test(cap) || n < 1 || n > 1000)
        e.capacity =
          "Capacity must be a whole number from 1 to 1000. Leave it empty for unlimited.";
    }
    return e;
  };

  const focusField = (key) => {
    const el = document.getElementById("ef-" + key);
    if (el) el.focus();
  };

  const onSubmit = (ev) => {
    ev.preventDefault();
    const e = validate(values);
    setErrors(e);
    const keys = Object.keys(e);
    if (keys.length) {
      focusField(keys[0]);
      return;
    }
    setSaving(true);
    const t = setTimeout(() => {
      setSaving(false);
      setSaved(values);
      setDone(true);
    }, 700);
    timers.current.push(t);
  };

  const discard = () => {
    setValues(saved);
    setErrors({});
    setConfirmDiscard(false);
    setDone(false);
  };

  const prettyDate = () => {
    if (!values.date) return "Date not set yet";
    const d = new Date(values.date + "T" + (values.time || "00:00"));
    if (isNaN(d)) return "Date not set yet";
    return d.toLocaleDateString("en-GB", {
      weekday: "long",
      day: "numeric",
      month: "long",
      year: "numeric",
    });
  };
  const tzLabel = (TIMEZONES.find((t) => t.value === values.timezone) || TIMEZONES[0]).label;

  const inputStyle = (key) => ({
    borderColor: errors[key] ? accent : ink,
    borderRadius: brand.radius,
    color: ink,
    fontVariantNumeric: "tabular-nums",
  });
  const inputClass = "ef-f w-full border-2 bg-white px-3 py-2 text-base";

  const css =
    ".ef-f:focus-visible{outline:2px solid " +
    accent +
    ";outline-offset:2px}" +
    "@keyframes ef-in{from{opacity:0;transform:translateY(-4px)}to{opacity:1;transform:none}}" +
    ".ef-in{animation:ef-in .18s ease-out}" +
    "@keyframes ef-pulse{0%,100%{opacity:.45}50%{opacity:.18}}" +
    ".ef-sk{animation:ef-pulse 1.1s ease-in-out infinite}" +
    "@media (prefers-reduced-motion:reduce){.ef-in,.ef-sk{animation:none}}";

  const errorKeys = Object.keys(errors);

  const header = (
    <div className="border-b-2 pb-5" style={{ borderColor: ink }}>
      <button
        type="button"
        onClick={() => navigate("events")}
        className="ef-f -ml-1 inline-flex min-h-[44px] items-center gap-2 px-1 text-xs font-bold uppercase"
        style={{ letterSpacing: "0.1em", color: mute }}
      >
        <ArrowLeft size={14} aria-hidden="true" />
        My events
      </button>
      <div className="mt-2 flex flex-wrap items-end justify-between gap-6">
        <div className="max-w-xl">
          <h1
            className="text-[32px] font-bold leading-none tracking-tight"
            style={{ color: ink, fontFamily: brand.fontHeading }}
          >
            Edit event
          </h1>
          <p className="mt-3 text-sm leading-relaxed" style={{ color: mute }}>
            The same rules apply when you create an event and when you correct one. Saved changes
            show on the public page straight away, and every RSVP already given is kept.
          </p>
        </div>
        <div className="text-xs" style={{ color: mute }}>
          <div className="font-bold uppercase" style={{ letterSpacing: "0.1em", color: ink }}>
            Public link
          </div>
          <div className="mt-1 text-sm" style={{ color: ink, fontVariantNumeric: "tabular-nums" }}>
            rsvp.page/e/{EVENT.public_token}
          </div>
          <div className="mt-1">Last saved {EVENT.updated_at}</div>
        </div>
      </div>
    </div>
  );

  if (phase === "denied") {
    return (
      <div
        className="mx-auto max-w-5xl p-6"
        style={{ fontFamily: brand.fontBody, backgroundColor: brand.backgroundColor }}
      >
        <style>{css}</style>
        {header}
        <div className="mt-8 border-2 p-8" style={{ borderColor: ink }}>
          <Empty
            title="This event belongs to another organiser"
            description="Only the organiser who created an event can open or change it. Ask them for the public link if you want to RSVP, or create an event of your own."
            action={
              <Button
                onClick={() => navigate("events")}
                className="ef-f min-h-[44px] px-5 font-bold"
                style={{
                  backgroundColor: ink,
                  color: brand.backgroundColor,
                  borderRadius: brand.radius,
                }}
              >
                Back to my events
              </Button>
            }
          />
        </div>
      </div>
    );
  }

  if (phase === "loading") {
    return (
      <div
        className="mx-auto max-w-5xl p-6"
        style={{ fontFamily: brand.fontBody, backgroundColor: brand.backgroundColor }}
      >
        <style>{css}</style>
        {header}
        <p
          className="mt-6 text-xs font-bold uppercase"
          style={{ letterSpacing: "0.1em", color: mute }}
        >
          Loading event details
        </p>
        <div className="mt-4 grid gap-8 lg:grid-cols-[minmax(0,1fr)_320px]">
          <div className="space-y-6 border-2 p-6" style={{ borderColor: ink }}>
            {[72, 140, 56, 56, 96].map((h, i) => (
              <div
                key={i}
                className="ef-sk"
                style={{ height: h, backgroundColor: ink, opacity: 0.3 }}
              />
            ))}
          </div>
          <div className="ef-sk border-2" style={{ borderColor: ink, height: 260 }} />
        </div>
      </div>
    );
  }

  return (
    <div
      className="mx-auto max-w-5xl p-6"
      style={{ fontFamily: brand.fontBody, backgroundColor: brand.backgroundColor }}
    >
      <style>{css}</style>
      {header}

      <div className="mt-6 grid gap-8 lg:grid-cols-[minmax(0,1fr)_320px]">
        <form onSubmit={onSubmit} noValidate className="min-w-0">
          {done ? (
            <div
              className="ef-in mb-6 flex flex-wrap items-start gap-4 border-2 p-4"
              role="status"
              style={{ borderColor: ink }}
            >
              <CheckCircle size={20} aria-hidden="true" style={{ color: ink }} className="mt-0.5" />
              <div className="min-w-0 flex-1">
                <p className="text-sm font-bold" style={{ color: ink }}>
                  Changes saved
                </p>
                <p className="mt-1 text-sm" style={{ color: mute }}>
                  Anyone opening rsvp.page/e/{EVENT.public_token} now sees the new details.
                </p>
              </div>
              <div className="flex gap-2">
                <Button
                  type="button"
                  onClick={() => navigate("public-event")}
                  className="ef-f min-h-[44px] border-2 bg-white px-4 text-sm font-bold"
                  style={{ borderColor: ink, color: ink, borderRadius: brand.radius }}
                >
                  View public page
                </Button>
                <Button
                  type="button"
                  onClick={() => navigate("event-detail")}
                  className="ef-f min-h-[44px] border-2 bg-white px-4 text-sm font-bold"
                  style={{ borderColor: ink, color: ink, borderRadius: brand.radius }}
                >
                  Event dashboard
                </Button>
              </div>
            </div>
          ) : null}

          {errorKeys.length ? (
            <div className="ef-in mb-6 border-2 p-4" role="alert" style={{ borderColor: accent }}>
              <p className="text-sm font-bold" style={{ color: accent }}>
                {errorKeys.length} {errorKeys.length === 1 ? "field needs" : "fields need"} fixing
                before this event can be saved. Nothing you typed was lost.
              </p>
              <ul className="mt-2 space-y-1">
                {errorKeys.map((k) => (
                  <li key={k}>
                    <button
                      type="button"
                      onClick={() => focusField(k)}
                      className="ef-f text-left text-xs underline"
                      style={{ color: ink }}
                    >
                      <span className="font-bold">{LABELS[k]}:</span> {errors[k]}
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}

          <div className="border-2 p-6" style={{ borderColor: ink }}>
            <h2
              className="text-lg font-bold tracking-tight"
              style={{ color: ink, fontFamily: brand.fontHeading }}
            >
              What is happening
            </h2>
            <div className="mt-5 space-y-6">
              <Field
                id="ef-title"
                label="Title"
                error={errors.title}
                count={values.title.length}
                max={MAX.title}
                hint="Shown at the top of the public page."
              >
                <Input
                  id="ef-title"
                  value={values.title}
                  onChange={(e) => set("title", e.target.value)}
                  className={inputClass}
                  style={inputStyle("title")}
                  aria-invalid={errors.title ? "true" : undefined}
                  aria-describedby={errors.title ? "ef-title-err" : undefined}
                />
              </Field>

              <Field
                id="ef-description"
                label="Description"
                error={errors.description}
                count={values.description.length}
                max={MAX.description}
                hint="Optional. What to bring, how to find the place, what happens after."
              >
                <Textarea
                  id="ef-description"
                  rows={5}
                  value={values.description}
                  onChange={(e) => set("description", e.target.value)}
                  className={inputClass + " leading-relaxed"}
                  style={inputStyle("description")}
                  aria-invalid={errors.description ? "true" : undefined}
                  aria-describedby={errors.description ? "ef-description-err" : undefined}
                />
              </Field>
            </div>

            <div className="my-6 border-t-2" style={{ borderColor: ink }} />

            <h2
              className="text-lg font-bold tracking-tight"
              style={{ color: ink, fontFamily: brand.fontHeading }}
            >
              When it starts
            </h2>
            <div className="mt-5 grid gap-6 sm:grid-cols-2">
              <Field id="ef-date" label="Date" error={errors.date} hint="Must be in the future.">
                <Input
                  id="ef-date"
                  type="date"
                  value={values.date}
                  onChange={(e) => set("date", e.target.value)}
                  className={inputClass}
                  style={inputStyle("date")}
                  aria-invalid={errors.date ? "true" : undefined}
                  aria-describedby={errors.date ? "ef-date-err" : undefined}
                />
              </Field>
              <Field id="ef-time" label="Start time" error={errors.time} hint="24 hour clock.">
                <Input
                  id="ef-time"
                  type="time"
                  value={values.time}
                  onChange={(e) => set("time", e.target.value)}
                  className={inputClass}
                  style={inputStyle("time")}
                  aria-invalid={errors.time ? "true" : undefined}
                  aria-describedby={errors.time ? "ef-time-err" : undefined}
                />
              </Field>
              <div className="sm:col-span-2">
                <Field
                  id="ef-timezone"
                  label="Timezone"
                  hint="Guests see the date and time in this zone, whatever their own."
                >
                  <Select
                    id="ef-timezone"
                    value={values.timezone}
                    onChange={(e) => set("timezone", e.target.value)}
                    className={inputClass}
                    style={inputStyle("timezone")}
                  >
                    {TIMEZONES.map((t) => (
                      <option key={t.value} value={t.value}>
                        {t.label}
                      </option>
                    ))}
                  </Select>
                </Field>
              </div>
            </div>

            <div className="my-6 border-t-2" style={{ borderColor: ink }} />

            <h2
              className="text-lg font-bold tracking-tight"
              style={{ color: ink, fontFamily: brand.fontHeading }}
            >
              Where and how many
            </h2>
            <div className="mt-5 space-y-6">
              <Field
                id="ef-location"
                label="Location"
                error={errors.location}
                count={values.location.trim().length}
                max={MAX.location}
                hint="Venue, room or address. Guests read this before they answer."
              >
                <Input
                  id="ef-location"
                  value={values.location}
                  onChange={(e) => set("location", e.target.value)}
                  className={inputClass}
                  style={inputStyle("location")}
                  aria-invalid={errors.location ? "true" : undefined}
                  aria-describedby={errors.location ? "ef-location-err" : undefined}
                />
              </Field>

              <Field
                id="ef-capacity"
                label="Capacity"
                error={errors.capacity}
                hint="Optional. A whole number from 1 to 1000. Leave it empty for unlimited places."
              >
                <div className="flex flex-wrap items-center gap-3">
                  <Input
                    id="ef-capacity"
                    type="number"
                    inputMode="numeric"
                    min="1"
                    max="1000"
                    value={values.capacity}
                    onChange={(e) => set("capacity", e.target.value)}
                    className={inputClass + " sm:w-40"}
                    style={inputStyle("capacity")}
                    aria-invalid={errors.capacity ? "true" : undefined}
                    aria-describedby={errors.capacity ? "ef-capacity-err" : undefined}
                  />
                  <span className="text-sm" style={{ color: mute }}>
                    {values.capacity.trim() === ""
                      ? "Unlimited places"
                      : "Places, including extra guests"}
                  </span>
                </div>
              </Field>
            </div>

            <div
              className="sticky bottom-0 mt-8 flex flex-wrap items-center gap-4 border-t-2 py-4"
              style={{ borderColor: ink, backgroundColor: brand.backgroundColor }}
            >
              <Button
                type="submit"
                disabled={saving}
                className="ef-f min-h-[44px] px-6 text-base font-bold"
                style={{
                  backgroundColor: ink,
                  color: brand.backgroundColor,
                  borderRadius: brand.radius,
                  opacity: saving ? 0.55 : 1,
                  transition: "opacity 150ms ease",
                }}
              >
                {saving ? "Saving changes…" : "Save changes"}
              </Button>

              {confirmDiscard ? (
                <div className="ef-in flex flex-wrap items-center gap-3">
                  <span className="text-xs font-bold" style={{ color: accent }}>
                    Drop your edits and go back to the saved version?
                  </span>
                  <Button
                    type="button"
                    onClick={discard}
                    className="ef-f min-h-[44px] border-2 bg-white px-4 text-sm font-bold"
                    style={{ borderColor: accent, color: accent, borderRadius: brand.radius }}
                  >
                    Yes, discard
                  </Button>
                  <Button
                    type="button"
                    onClick={() => setConfirmDiscard(false)}
                    className="ef-f min-h-[44px] bg-white px-3 text-sm font-bold underline"
                    style={{ color: ink, borderRadius: brand.radius }}
                  >
                    Keep editing
                  </Button>
                </div>
              ) : dirty ? (
                <Button
                  type="button"
                  onClick={() => setConfirmDiscard(true)}
                  className="ef-f min-h-[44px] border-2 bg-white px-4 text-sm font-bold"
                  style={{ borderColor: ink, color: ink, borderRadius: brand.radius }}
                >
                  Discard changes
                </Button>
              ) : (
                <span className="text-xs" style={{ color: mute }}>
                  Everything here matches the saved event.
                </span>
              )}
            </div>
          </div>
        </form>

        <aside className="h-fit border-2 lg:sticky lg:top-6" style={{ borderColor: ink }}>
          <div
            className="flex items-center justify-between border-b-2 px-4 py-3"
            style={{ borderColor: ink }}
          >
            <h2
              className="text-xs font-bold uppercase"
              style={{ letterSpacing: "0.1em", color: ink }}
            >
              Guest preview
            </h2>
            {dirty ? (
              <Badge
                className="border-2 px-2 py-0.5 text-[11px] font-bold uppercase"
                style={{
                  borderColor: accent,
                  color: accent,
                  backgroundColor: brand.backgroundColor,
                  borderRadius: brand.radius,
                }}
              >
                Unsaved
              </Badge>
            ) : null}
          </div>
          <div className="space-y-5 p-4">
            <p
              className="text-xl font-bold leading-tight tracking-tight"
              style={{ color: ink, fontFamily: brand.fontHeading }}
            >
              {values.title.trim() || "Untitled event"}
            </p>
            <dl className="space-y-3 text-sm" style={{ fontVariantNumeric: "tabular-nums" }}>
              <div className="flex gap-3">
                <Calendar
                  size={15}
                  aria-hidden="true"
                  className="mt-0.5 shrink-0"
                  style={{ color: mute }}
                />
                <div>
                  <dt className="sr-only">Date</dt>
                  <dd style={{ color: ink }}>{prettyDate()}</dd>
                </div>
              </div>
              <div className="flex gap-3">
                <Clock
                  size={15}
                  aria-hidden="true"
                  className="mt-0.5 shrink-0"
                  style={{ color: mute }}
                />
                <div>
                  <dt className="sr-only">Start time</dt>
                  <dd style={{ color: ink }}>
                    {values.time || "Time not set yet"}
                    <span className="block text-xs" style={{ color: mute }}>
                      {tzLabel}
                    </span>
                  </dd>
                </div>
              </div>
              <div className="flex gap-3">
                <Home
                  size={15}
                  aria-hidden="true"
                  className="mt-0.5 shrink-0"
                  style={{ color: mute }}
                />
                <div>
                  <dt className="sr-only">Location</dt>
                  <dd style={{ color: ink }}>{values.location.trim() || "Location not set yet"}</dd>
                </div>
              </div>
            </dl>
            <p
              className="text-sm leading-relaxed"
              style={{ color: values.description.trim() ? ink : mute }}
            >
              {values.description.trim()
                ? values.description.trim().slice(0, 240) +
                  (values.description.trim().length > 240 ? "…" : "")
                : "No description yet. Guests see only the title, date, time and place."}
            </p>
          </div>
          <div className="border-t-2 px-4 py-3" style={{ borderColor: ink }}>
            <p className="text-xs leading-relaxed" style={{ color: mute }}>
              Names, emails and the number coming stay with you. The public page never shows them.
            </p>
            <Button
              type="button"
              onClick={() => navigate("public-event")}
              className="ef-f mt-3 min-h-[44px] w-full border-2 bg-white px-4 text-sm font-bold"
              style={{ borderColor: ink, color: ink, borderRadius: brand.radius }}
            >
              Open the public page
            </Button>
          </div>
        </aside>
      </div>
    </div>
  );
}
