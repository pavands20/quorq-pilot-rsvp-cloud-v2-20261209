// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.
import React from "react";
import { useSearchParams } from "react-router-dom";
import { DateTime } from "luxon";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { api } from "@/api/client";

const { Table, THead, TBody, TR, TH, TD, Empty, Button, Input, Label } = UI;

const { Check, X, AlertCircle, CheckCircle } = Icons;

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

const RSVP_EMPTY = { name: "", email: "", response: "", extraGuests: "0" };

// Local checks for what the RSVP form must get right before it is even sent
// (AC-023, AC-024, AC-025, NFR-003): a name, a valid-format email, and a chosen
// response. Extra guests only applies to a Yes answer; No and Maybe never send it.
function validateRsvp(v) {
  const errors = {};
  if (!v.name.trim()) errors.name = "Enter your name.";

  const email = v.email.trim();
  if (!email) errors.email = "Enter your email address.";
  else if (!EMAIL_RE.test(email)) errors.email = "Enter a valid email address.";

  if (!v.response) errors.response = "Choose a response: Yes, No or Maybe.";

  if (v.response === "yes") {
    const guests = v.extraGuests.trim();
    if (guests !== "") {
      const n = Number(guests);
      if (!/^\d+$/.test(guests) || n < 0 || n > 5)
        errors.extraGuests = "Extra guests must be a whole number from 0 to 5.";
    }
  }
  return errors;
}

function fieldFromRsvpMessage(message) {
  if (/email/i.test(message)) return "email";
  if (/extra guests/i.test(message)) return "extraGuests";
  if (/response/i.test(message)) return "response";
  if (/name/i.test(message)) return "name";
  return undefined;
}

function rsvpErrorMessage(error) {
  if (error && typeof error === "object" && typeof error.detail === "string") {
    return error.detail;
  }
  return "Something went wrong. Please try again.";
}

// Public event page (US-008): anyone with the link reads an event's details, in its
// own timezone, with no attendee data of any kind and no sign-in (AC-019, AC-020).
// An unknown link is told plainly, rather than left to guess at a blank page (AC-021).
export default function Screen() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") ?? "";
  const ink = brand.primaryColor;
  const paper = brand.backgroundColor;
  const quiet = brand.neutralColor;
  const accent = brand.accentColor;
  const rule2 = "2px solid " + ink;
  const hair = "1px solid rgba(17,17,17,0.15)";

  // loading | ready | missing | error
  const [status, setStatus] = React.useState("loading");
  const [event, setEvent] = React.useState(null);

  const [rsvpValues, setRsvpValues] = React.useState(RSVP_EMPTY);
  const [rsvpErrors, setRsvpErrors] = React.useState({});
  const [rsvpFormError, setRsvpFormError] = React.useState("");
  const [rsvpSubmitting, setRsvpSubmitting] = React.useState(false);
  const [rsvpResult, setRsvpResult] = React.useState(null);

  React.useEffect(() => {
    let cancelled = false;

    async function load() {
      if (!token) {
        setStatus("missing");
        return;
      }
      setStatus("loading");
      const { data, error, response } = await api.GET("/public/events/{token}", {
        params: { path: { token } },
      });
      if (cancelled) return;
      if (error || !data) {
        setStatus(response?.status === 404 ? "missing" : "error");
        return;
      }
      setEvent(data);
      setStatus("ready");
    }

    load();
    return () => {
      cancelled = true;
    };
  }, [token]);

  const setRsvpField = (key, value) => {
    setRsvpValues((v) => ({ ...v, [key]: value }));
    setRsvpErrors((e) => {
      if (!e[key]) return e;
      const next = { ...e };
      delete next[key];
      return next;
    });
    setRsvpFormError("");
  };

  const focusRsvpField = (key) => {
    const el = document.getElementById("rsvp-" + key);
    if (el) el.focus();
  };

  const onSubmitRsvp = async (ev) => {
    ev.preventDefault();
    const localErrors = validateRsvp(rsvpValues);
    setRsvpErrors(localErrors);
    setRsvpFormError("");
    const keys = Object.keys(localErrors);
    if (keys.length) {
      focusRsvpField(keys[0] === "response" ? "response-yes" : keys[0]);
      return;
    }

    setRsvpSubmitting(true);
    const body = {
      name: rsvpValues.name.trim(),
      email: rsvpValues.email.trim(),
      response: rsvpValues.response,
      extraGuests: rsvpValues.response === "yes" ? Number(rsvpValues.extraGuests.trim() || "0") : 0,
    };
    const { data, error } = await api.POST("/public/events/{token}/rsvp", {
      params: { path: { token } },
      body,
    });
    setRsvpSubmitting(false);

    if (error) {
      const message = rsvpErrorMessage(error);
      const field = fieldFromRsvpMessage(message);
      if (field) {
        setRsvpErrors({ [field]: message });
        focusRsvpField(field === "response" ? "response-yes" : field);
      } else {
        setRsvpFormError(message);
      }
      return;
    }

    setRsvpResult(data);
  };

  const start = event
    ? DateTime.fromISO(`${event.date}T${event.time}`, { zone: event.timezone })
    : null;
  const dateLabel =
    start && start.isValid ? start.toFormat("cccc d LLLL yyyy") : (event?.date ?? "");
  const timeLabel = start && start.isValid ? start.toFormat("HH:mm") : (event?.time ?? "");
  const tzLabel =
    start && start.isValid ? (start.offsetNameShort ?? event?.timezone) : (event?.timezone ?? "");

  const detailRows = event
    ? [
        { k: "Date", v: dateLabel },
        { k: "Start time", v: timeLabel + (tzLabel ? " " + tzLabel : "") },
        { k: "Location", v: event.location },
      ]
    : [];

  return (
    <div
      className="min-h-full px-4 py-8 sm:px-6 lg:px-10"
      style={{ backgroundColor: paper, color: ink, fontFamily: brand.fontBody }}
    >
      <div className="mx-auto max-w-5xl">
        <header className="max-w-2xl">
          <p className="text-[11px] font-bold uppercase tracking-[0.16em]" style={{ color: quiet }}>
            Invitation
          </p>
          <h1
            className="mt-2 text-[30px] font-bold leading-[1.1] tracking-[-0.02em] sm:text-[38px]"
            style={{ fontFamily: brand.fontHeading }}
          >
            {status === "missing"
              ? "This event could not be found"
              : status === "error"
                ? "The event could not be loaded"
                : status === "loading"
                  ? "Opening the invitation"
                  : event.title}
          </h1>
        </header>

        <div className="mt-8" style={{ borderTop: rule2 }} />

        {status === "loading" ? (
          <div className="mt-8 max-w-2xl" aria-busy="true" aria-live="polite">
            <p className="text-[15px] leading-relaxed" style={{ color: quiet }}>
              Loading the event details.
            </p>
          </div>
        ) : status === "missing" ? (
          <div className="mt-8 max-w-2xl" style={{ border: rule2 }}>
            <Empty
              title="This event could not be found"
              description="The link may be mistyped, or the organiser may have removed the event. Ask whoever invited you to send the link again."
            />
          </div>
        ) : status === "error" ? (
          <div className="mt-8 max-w-2xl px-4 py-4" role="alert" style={{ border: rule2 }}>
            <p className="flex gap-2 text-[15px] leading-relaxed" style={{ color: accent }}>
              <AlertCircle size={16} aria-hidden="true" className="mt-0.5 shrink-0" />
              <span>The event details did not load. Try reloading the page.</span>
            </p>
          </div>
        ) : (
          <div className="mt-8 max-w-3xl">
            <h2
              className="text-[11px] font-bold uppercase tracking-[0.14em]"
              style={{ color: quiet }}
            >
              Event details
            </h2>
            <div className="mt-4" style={{ border: rule2, fontVariantNumeric: "tabular-nums" }}>
              <Table className="w-full text-left">
                <THead>
                  <TR style={{ borderBottom: rule2 }}>
                    <TH
                      scope="col"
                      className="w-[34%] px-3 py-2 text-[11px] font-bold uppercase tracking-[0.12em]"
                    >
                      Detail
                    </TH>
                    <TH
                      scope="col"
                      className="px-3 py-2 text-[11px] font-bold uppercase tracking-[0.12em]"
                    >
                      Value
                    </TH>
                  </TR>
                </THead>
                <TBody>
                  {detailRows.map((r) => (
                    <TR key={r.k} style={{ borderBottom: hair }}>
                      <TH
                        scope="row"
                        className="px-3 py-2.5 align-top text-[13px] font-semibold"
                        style={{ color: quiet }}
                      >
                        {r.k}
                      </TH>
                      <TD className="px-3 py-2.5 align-top text-[15px]">{r.v}</TD>
                    </TR>
                  ))}
                  <TR>
                    <TH
                      scope="row"
                      className="px-3 py-2.5 align-top text-[13px] font-semibold"
                      style={{ color: quiet }}
                    >
                      RSVPs
                    </TH>
                    <TD className="px-3 py-2.5 align-top text-[15px]">
                      <span
                        className="inline-flex items-center gap-1.5 px-2 py-0.5 text-[13px] font-semibold"
                        style={{
                          border: "2px solid " + (event.isOpen ? ink : accent),
                          color: event.isOpen ? ink : accent,
                        }}
                      >
                        {event.isOpen ? (
                          <Check size={13} aria-hidden="true" />
                        ) : (
                          <X size={13} aria-hidden="true" />
                        )}
                        {event.isOpen ? "Open" : "Closed"}
                      </span>
                    </TD>
                  </TR>
                </TBody>
              </Table>
            </div>

            {!event.isOpen ? (
              <p
                role="status"
                className="mt-5 flex items-center gap-2 px-3 py-2 text-[15px] font-semibold"
                style={{ border: rule2, color: accent }}
              >
                <X size={14} aria-hidden="true" /> RSVPs are closed
              </p>
            ) : null}

            {event.description ? (
              <>
                <h3
                  className="mt-7 text-[11px] font-bold uppercase tracking-[0.14em]"
                  style={{ color: quiet }}
                >
                  About this event
                </h3>
                {event.description.split("\n\n").map((p, i) => (
                  <p key={i} className="mt-3 max-w-[64ch] text-[15px] leading-[1.6]">
                    {p}
                  </p>
                ))}
              </>
            ) : null}

            {event.isOpen ? (
              <div className="mt-8 max-w-xl">
                <h3
                  className="text-[11px] font-bold uppercase tracking-[0.14em]"
                  style={{ color: quiet }}
                >
                  Your RSVP
                </h3>

                {rsvpResult ? (
                  <p
                    role="status"
                    className="mt-4 flex items-start gap-2 px-3 py-2 text-[15px] font-semibold"
                    style={{ border: rule2, color: ink }}
                  >
                    <CheckCircle size={16} aria-hidden="true" className="mt-0.5 shrink-0" />
                    <span>
                      Thanks, {rsvpResult.name}. Your answer ({rsvpResult.response}) is recorded.
                    </span>
                  </p>
                ) : (
                  <form onSubmit={onSubmitRsvp} noValidate className="mt-4 space-y-5">
                    {rsvpFormError ? (
                      <p
                        role="alert"
                        className="flex items-start gap-2 px-3 py-2 text-[15px] font-semibold"
                        style={{ border: rule2, color: accent }}
                      >
                        <AlertCircle size={16} aria-hidden="true" className="mt-0.5 shrink-0" />
                        <span>{rsvpFormError}</span>
                      </p>
                    ) : null}

                    <div className="space-y-1.5">
                      <Label htmlFor="rsvp-name" className="text-xs font-bold uppercase">
                        Name
                      </Label>
                      <Input
                        id="rsvp-name"
                        value={rsvpValues.name}
                        onChange={(e) => setRsvpField("name", e.target.value)}
                        className="w-full border-2 bg-white px-3 py-2 text-base"
                        style={{ borderColor: rsvpErrors.name ? accent : ink }}
                        aria-invalid={rsvpErrors.name ? "true" : undefined}
                        aria-describedby={rsvpErrors.name ? "rsvp-name-err" : undefined}
                      />
                      {rsvpErrors.name ? (
                        <p
                          id="rsvp-name-err"
                          className="text-xs font-bold"
                          style={{ color: accent }}
                        >
                          {rsvpErrors.name}
                        </p>
                      ) : null}
                    </div>

                    <div className="space-y-1.5">
                      <Label htmlFor="rsvp-email" className="text-xs font-bold uppercase">
                        Email
                      </Label>
                      <Input
                        id="rsvp-email"
                        type="email"
                        value={rsvpValues.email}
                        onChange={(e) => setRsvpField("email", e.target.value)}
                        className="w-full border-2 bg-white px-3 py-2 text-base"
                        style={{ borderColor: rsvpErrors.email ? accent : ink }}
                        aria-invalid={rsvpErrors.email ? "true" : undefined}
                        aria-describedby={rsvpErrors.email ? "rsvp-email-err" : undefined}
                      />
                      {rsvpErrors.email ? (
                        <p
                          id="rsvp-email-err"
                          className="text-xs font-bold"
                          style={{ color: accent }}
                        >
                          {rsvpErrors.email}
                        </p>
                      ) : null}
                    </div>

                    <fieldset className="space-y-1.5">
                      <legend className="text-xs font-bold uppercase" style={{ color: ink }}>
                        Will you attend?
                      </legend>
                      <div className="mt-1 flex gap-4">
                        {["yes", "no", "maybe"].map((option) => (
                          <label
                            key={option}
                            htmlFor={"rsvp-response-" + option}
                            className="flex items-center gap-1.5 text-[15px] capitalize"
                          >
                            <Input
                              id={"rsvp-response-" + option}
                              type="radio"
                              name="rsvp-response"
                              value={option}
                              checked={rsvpValues.response === option}
                              onChange={() => setRsvpField("response", option)}
                              className="h-4 w-4 border-2"
                              style={{ width: "auto" }}
                            />
                            {option}
                          </label>
                        ))}
                      </div>
                      {rsvpErrors.response ? (
                        <p
                          id="rsvp-response-err"
                          className="text-xs font-bold"
                          style={{ color: accent }}
                        >
                          {rsvpErrors.response}
                        </p>
                      ) : null}
                    </fieldset>

                    {rsvpValues.response === "yes" ? (
                      <div className="space-y-1.5">
                        <Label htmlFor="rsvp-extraGuests" className="text-xs font-bold uppercase">
                          Extra guests
                        </Label>
                        <Input
                          id="rsvp-extraGuests"
                          type="number"
                          inputMode="numeric"
                          min="0"
                          max="5"
                          value={rsvpValues.extraGuests}
                          onChange={(e) => setRsvpField("extraGuests", e.target.value)}
                          className="w-28 border-2 bg-white px-3 py-2 text-base"
                          style={{ borderColor: rsvpErrors.extraGuests ? accent : ink }}
                          aria-invalid={rsvpErrors.extraGuests ? "true" : undefined}
                          aria-describedby={
                            rsvpErrors.extraGuests ? "rsvp-extraGuests-err" : undefined
                          }
                        />
                        {rsvpErrors.extraGuests ? (
                          <p
                            id="rsvp-extraGuests-err"
                            className="text-xs font-bold"
                            style={{ color: accent }}
                          >
                            {rsvpErrors.extraGuests}
                          </p>
                        ) : null}
                      </div>
                    ) : null}

                    <Button
                      type="submit"
                      disabled={rsvpSubmitting}
                      className="min-h-[44px] px-6 text-base font-bold"
                      style={{
                        backgroundColor: ink,
                        color: paper,
                        opacity: rsvpSubmitting ? 0.55 : 1,
                      }}
                    >
                      {rsvpSubmitting ? "Submitting…" : "Submit RSVP"}
                    </Button>
                  </form>
                )}
              </div>
            ) : null}
          </div>
        )}
      </div>
    </div>
  );
}
