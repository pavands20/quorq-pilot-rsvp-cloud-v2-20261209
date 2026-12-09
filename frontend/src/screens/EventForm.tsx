// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.

import React from "react";
import { useSearchParams } from "react-router-dom";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { useNavigate } from "@/lib/navigate";
import { api } from "@/api/client";

const { Button, Input, Textarea, Label, Select } = UI;
const { AlertCircle, CheckCircle } = Icons;

const MAX = { title: 120, description: 2000, location: 200 };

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

const EMPTY = {
  title: "",
  description: "",
  location: "",
  date: "",
  time: "",
  timezone: TIMEZONES[0].value,
  capacity: "",
};

// Local checks for the parts every submission must get right before it is even sent
// (AC-010, AC-011, NFR-003): required fields and length limits. The future-start check
// stays with the server, which alone knows how to read "future" in the event's own
// timezone.
function validate(v) {
  const errors = {};
  const title = v.title.trim();
  if (!title) errors.title = "Enter a title so guests know what they are answering.";
  else if (title.length > MAX.title)
    errors.title = "Title is " + title.length + " characters. Keep it to 120 or fewer.";

  if (v.description.length > MAX.description)
    errors.description =
      "Description is " + v.description.length + " characters. Keep it to 2000 or fewer.";

  const loc = v.location.trim();
  if (!loc) errors.location = "Enter where the event takes place.";
  else if (loc.length > MAX.location)
    errors.location = "Location is " + loc.length + " characters. Keep it to 200 or fewer.";

  if (!v.date) errors.date = "Choose the event date.";
  if (!v.time) errors.time = "Choose the start time.";

  const cap = v.capacity.trim();
  if (cap !== "") {
    const n = Number(cap);
    if (!/^\d+$/.test(cap) || n < 1 || n > 1000)
      errors.capacity =
        "Capacity must be a whole number from 1 to 1000. Leave it empty for unlimited.";
  }
  return errors;
}

// The API refuses one field at a time with a message that names it (app/errors.py), so
// matching the field it names is enough to show the message under the right input.
function fieldFromMessage(message) {
  if (/title/i.test(message)) return "title";
  if (/description/i.test(message)) return "description";
  if (/location/i.test(message)) return "location";
  if (/capacity/i.test(message)) return "capacity";
  if (/date\/?\s*time/i.test(message)) return "date";
  return undefined;
}

function errorMessage(error) {
  if (error && typeof error === "object" && typeof error.detail === "string") {
    return error.detail;
  }
  return "Something went wrong. Please try again.";
}

const Field = ({ id, label, hint, error, count, max, children }) => (
  <div className="space-y-2">
    <div className="flex items-baseline justify-between gap-4">
      <Label
        htmlFor={id}
        className="text-xs font-bold uppercase"
        style={{ color: brand.primaryColor }}
      >
        {label}
      </Label>
      {typeof count === "number" ? (
        <span
          className="text-xs"
          style={{ color: count > max ? brand.accentColor : brand.neutralColor }}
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
        className="flex items-start gap-1.5 text-xs font-bold"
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
  const [searchParams] = useSearchParams();
  const eventId = searchParams.get("id");
  const isEdit = Boolean(eventId);

  const [values, setValues] = React.useState(EMPTY);
  const [errors, setErrors] = React.useState({});
  const [formError, setFormError] = React.useState("");
  const [submitting, setSubmitting] = React.useState(false);
  const [created, setCreated] = React.useState(null);
  const [updated, setUpdated] = React.useState(false);
  // "loading" while the owned event's details are fetched (edit mode only), "denied"
  // when the event belongs to another organiser or no longer exists (AC-013, NFR-009).
  const [loadState, setLoadState] = React.useState(isEdit ? "loading" : "ready");

  const ink = brand.primaryColor;
  const mute = brand.neutralColor;
  const accent = brand.accentColor;

  React.useEffect(() => {
    if (!isEdit) return;
    let cancelled = false;
    (async () => {
      const { data, error } = await api.GET("/events/{event_id}", {
        params: { path: { event_id: eventId } },
      });
      if (cancelled) return;
      if (error) {
        setLoadState("denied");
        return;
      }
      setValues({
        title: data.title,
        description: data.description ?? "",
        location: data.location,
        date: data.date,
        time: data.time,
        timezone: data.timezone,
        capacity: data.capacity == null ? "" : String(data.capacity),
      });
      setLoadState("ready");
    })();
    return () => {
      cancelled = true;
    };
  }, [eventId, isEdit]);

  const set = (key, value) => {
    setValues((v) => ({ ...v, [key]: value }));
    setErrors((e) => {
      if (!e[key]) return e;
      const next = { ...e };
      delete next[key];
      return next;
    });
    setFormError("");
  };

  const focusField = (key) => {
    const el = document.getElementById("ef-" + key);
    if (el) el.focus();
  };

  const onSubmit = async (ev) => {
    ev.preventDefault();
    const localErrors = validate(values);
    setErrors(localErrors);
    setFormError("");
    const keys = Object.keys(localErrors);
    if (keys.length) {
      focusField(keys[0]);
      return;
    }

    setSubmitting(true);
    const body = {
      title: values.title.trim(),
      description: values.description.trim() === "" ? undefined : values.description.trim(),
      location: values.location.trim(),
      date: values.date,
      time: values.time,
      timezone: values.timezone,
      capacity: values.capacity.trim() === "" ? undefined : Number(values.capacity.trim()),
    };
    // Any field sent is checked against the same rules as creation (AC-012); the event
    // itself is scoped to the caller by the API (AC-013), so an id for another
    // organiser's event is refused rather than applied.
    const { data, error } = isEdit
      ? await api.PATCH("/events/{event_id}", { params: { path: { event_id: eventId } }, body })
      : await api.POST("/events", { body });
    setSubmitting(false);

    if (error) {
      const message = errorMessage(error);
      const field = fieldFromMessage(message);
      if (field) {
        setErrors({ [field]: message });
        focusField(field);
      } else {
        setFormError(message);
      }
      return;
    }

    if (isEdit) setUpdated(true);
    else setCreated(data);
  };

  const inputStyle = (key) => ({
    borderColor: errors[key] ? accent : ink,
    borderRadius: brand.radius,
    color: ink,
  });
  const inputClass = "w-full border-2 bg-white px-3 py-2 text-base";

  if (isEdit && loadState === "loading") {
    return (
      <div className="mx-auto max-w-2xl p-6" style={{ fontFamily: brand.fontBody }}>
        <p role="status" className="text-sm" style={{ color: mute }}>
          Loading event…
        </p>
      </div>
    );
  }

  if (isEdit && loadState === "denied") {
    return (
      <div className="mx-auto max-w-2xl p-6" style={{ fontFamily: brand.fontBody }}>
        <div className="border-2 p-6" style={{ borderColor: accent }} role="alert">
          <div className="flex items-start gap-3">
            <AlertCircle
              size={20}
              aria-hidden="true"
              style={{ color: accent }}
              className="mt-0.5"
            />
            <div>
              <h1
                className="text-xl font-bold"
                style={{ color: ink, fontFamily: brand.fontHeading }}
              >
                This event is not yours
              </h1>
              <p className="mt-2 text-sm" style={{ color: mute }}>
                Only the organiser who created this event can view or change it.
              </p>
            </div>
          </div>
          <div className="mt-4 flex gap-2">
            <Button
              type="button"
              onClick={() => navigate("events")}
              className="min-h-[44px] px-4 text-sm font-bold"
              style={{
                backgroundColor: ink,
                color: brand.backgroundColor,
                borderRadius: brand.radius,
              }}
            >
              Back to my events
            </Button>
          </div>
        </div>
      </div>
    );
  }

  if (updated) {
    return (
      <div className="mx-auto max-w-2xl p-6" style={{ fontFamily: brand.fontBody }}>
        <div className="border-2 p-6" style={{ borderColor: ink }} role="status">
          <div className="flex items-start gap-3">
            <CheckCircle size={20} aria-hidden="true" style={{ color: ink }} className="mt-0.5" />
            <div>
              <h1
                className="text-xl font-bold"
                style={{ color: ink, fontFamily: brand.fontHeading }}
              >
                Event updated
              </h1>
              <p className="mt-2 text-sm" style={{ color: mute }}>
                Your changes are saved and shown on the public page.
              </p>
            </div>
          </div>
          <div className="mt-4 flex gap-2">
            <Button
              type="button"
              onClick={() => navigate("events")}
              className="min-h-[44px] px-4 text-sm font-bold"
              style={{
                backgroundColor: ink,
                color: brand.backgroundColor,
                borderRadius: brand.radius,
              }}
            >
              Back to my events
            </Button>
          </div>
        </div>
      </div>
    );
  }

  if (created) {
    return (
      <div className="mx-auto max-w-2xl p-6" style={{ fontFamily: brand.fontBody }}>
        <div className="border-2 p-6" style={{ borderColor: ink }} role="status">
          <div className="flex items-start gap-3">
            <CheckCircle size={20} aria-hidden="true" style={{ color: ink }} className="mt-0.5" />
            <div>
              <h1
                className="text-xl font-bold"
                style={{ color: ink, fontFamily: brand.fontHeading }}
              >
                Event created
              </h1>
              <p className="mt-2 text-sm" style={{ color: mute }}>
                Share this public link so guests can RSVP.
              </p>
              <p className="mt-2 text-sm font-bold" style={{ color: ink }}>
                rsvp.page/e/{created.publicToken}
              </p>
            </div>
          </div>
          <div className="mt-4 flex gap-2">
            <Button
              type="button"
              onClick={() => navigate("events")}
              className="min-h-[44px] px-4 text-sm font-bold"
              style={{
                backgroundColor: ink,
                color: brand.backgroundColor,
                borderRadius: brand.radius,
              }}
            >
              Back to my events
            </Button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl p-6" style={{ fontFamily: brand.fontBody }}>
      <h1
        className="text-2xl font-bold tracking-tight"
        style={{ color: ink, fontFamily: brand.fontHeading }}
      >
        {isEdit ? "Edit event" : "Create event"}
      </h1>
      <p className="mt-2 text-sm" style={{ color: mute }}>
        {isEdit
          ? "Change any field and save. The same rules as creating an event apply."
          : "Fill in the key details. A unique public link is created once you submit."}
      </p>

      {formError ? (
        <p
          role="alert"
          className="mt-4 border-2 p-3 text-sm font-bold"
          style={{ borderColor: accent, color: accent }}
        >
          {formError}
        </p>
      ) : null}

      <form onSubmit={onSubmit} noValidate className="mt-6 space-y-6">
        <Field
          id="ef-title"
          label="Title"
          error={errors.title}
          count={values.title.length}
          max={MAX.title}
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
          hint="Optional."
        >
          <Textarea
            id="ef-description"
            rows={4}
            value={values.description}
            onChange={(e) => set("description", e.target.value)}
            className={inputClass}
            style={inputStyle("description")}
            aria-invalid={errors.description ? "true" : undefined}
            aria-describedby={errors.description ? "ef-description-err" : undefined}
          />
        </Field>

        <Field
          id="ef-location"
          label="Location"
          error={errors.location}
          count={values.location.length}
          max={MAX.location}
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

        <div className="grid gap-6 sm:grid-cols-2">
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
          <Field id="ef-time" label="Start time" error={errors.time}>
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
        </div>

        <Field id="ef-timezone" label="Timezone" hint="Guests see the date and time in this zone.">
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

        <Field
          id="ef-capacity"
          label="Capacity"
          error={errors.capacity}
          hint="Optional. A whole number from 1 to 1000. Leave it empty for unlimited places."
        >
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
        </Field>

        <Button
          type="submit"
          disabled={submitting}
          className="min-h-[44px] px-6 text-base font-bold"
          style={{
            backgroundColor: ink,
            color: brand.backgroundColor,
            borderRadius: brand.radius,
            opacity: submitting ? 0.55 : 1,
          }}
        >
          {isEdit
            ? submitting
              ? "Saving changes…"
              : "Save changes"
            : submitting
              ? "Creating event…"
              : "Create event"}
        </Button>
      </form>
    </div>
  );
}
