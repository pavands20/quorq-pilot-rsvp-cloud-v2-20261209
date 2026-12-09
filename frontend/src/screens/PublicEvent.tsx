// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.

import React from "react";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";

const { Button, Input, Label, Select, Table, THead, TBody, TR, TH, TD, Empty } = UI;

const { Check, X, AlertCircle, CheckCircle } = Icons;

const EVENT = {
  title: "Winter season launch: Harbour Rowing Club",
  date_label: "Saturday 17 January 2026",
  time_label: "18:30",
  timezone_label: "Europe/London (GMT)",
  location: "Brunswick Boathouse, 14 Quay Road, Bristol BS1 6AN",
  description:
    "Crews for the spring head races are posted at 18:30, then Hanne walks through the training plan for January and February. Bring indoor shoes for the erg room.\n\nFood is laid on from 19:15 in the upstairs bar: slow-cooked lamb, a vegetarian tagine and bread from Mokoko. Tell us your extras so the kitchen counts right. Parking on Quay Road is free after 18:00.",
};

const KNOWN_EMAILS = ["rosa.imrie@northquay.co.uk", "dev.ramanathan@brunelmail.com"];

const SCENARIOS = [
  { key: "open", label: "Open" },
  { key: "full", label: "At capacity" },
  { key: "closed", label: "Closed by organiser" },
  { key: "started", label: "Event has started" },
  { key: "loading", label: "Loading" },
  { key: "missing", label: "Link not found" },
  { key: "failing", label: "Save fails" },
];

const RESPONSES = ["Yes", "No", "Maybe"];
const EXTRA_OPTIONS = [0, 1, 2, 3, 4, 5].map((n) => ({
  value: String(n),
  label: n === 1 ? "1 extra guest" : n + " extra guests",
}));

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function Screen() {
  const ink = brand.primaryColor;
  const paper = brand.backgroundColor;
  const quiet = brand.neutralColor;
  const accent = brand.accentColor;
  const rule2 = "2px solid " + ink;
  const hair = "1px solid rgba(17,17,17,0.15)";

  const [scenario, setScenario] = React.useState("open");
  const [name, setName] = React.useState("");
  const [email, setEmail] = React.useState("");
  const [response, setResponse] = React.useState("");
  const [extras, setExtras] = React.useState("0");
  const [errors, setErrors] = React.useState({});
  const [saveError, setSaveError] = React.useState(null);
  const [phase, setPhase] = React.useState("form"); // form | saving | saved
  const [wasUpdate, setWasUpdate] = React.useState(false);
  const timer = React.useRef(null);

  React.useEffect(() => () => clearTimeout(timer.current), []);

  const rsvpsClosed = scenario === "closed" || scenario === "started";
  const isFull = scenario === "full";

  function switchScenario(key) {
    clearTimeout(timer.current);
    setScenario(key);
    setPhase("form");
    setErrors({});
    setSaveError(null);
  }

  function submit(e) {
    e.preventDefault();
    const next = {};
    if (!name.trim()) next.name = "Enter your name so the organiser knows who answered.";
    if (!email.trim()) next.email = "Enter your email address.";
    else if (!EMAIL_RE.test(email.trim()))
      next.email = "That address needs an @ and a domain, like rosa@northquay.co.uk.";
    if (!response) next.response = "Choose Yes, No or Maybe.";
    if (!next.response && response === "Yes" && isFull) next.capacity = "This event is full";
    setErrors(next);
    setSaveError(null);
    if (Object.keys(next).length) return;

    setPhase("saving");
    timer.current = setTimeout(() => {
      if (scenario === "failing") {
        setSaveError(
          "Your answer did not reach the organiser: the connection dropped while saving. Nothing you typed was lost.",
        );
        setPhase("form");
      } else {
        setWasUpdate(KNOWN_EMAILS.indexOf(email.trim().toLowerCase()) > -1);
        setPhase("saved");
      }
    }, 700);
  }

  const labelCls = "block text-[11px] font-bold uppercase tracking-[0.14em]";
  const fieldCls = "h-11 w-full rounded-none border-2 bg-transparent px-3 text-[15px]";

  function FieldError({ id, children }) {
    if (!children) return null;
    return (
      <p
        id={id}
        role="alert"
        className="mt-1.5 flex gap-1.5 text-[13px] leading-snug"
        style={{ color: accent }}
      >
        <AlertCircle size={14} aria-hidden="true" className="mt-0.5 shrink-0" />
        <span>{children}</span>
      </p>
    );
  }

  const detailRows = [
    { k: "Date", v: EVENT.date_label },
    { k: "Start time", v: EVENT.time_label },
    { k: "Timezone", v: EVENT.timezone_label },
    { k: "Location", v: EVENT.location },
  ];

  return (
    <div
      className="min-h-full px-4 py-8 sm:px-6 lg:px-10"
      style={{ backgroundColor: paper, color: ink, fontFamily: brand.fontBody }}
    >
      <style>{`
        @keyframes obsIn { from { opacity: 0; transform: translateY(5px); } to { opacity: 1; transform: none; } }
        .obs-in { animation: obsIn 170ms ease-out both; }
        .obs-focus:focus-visible { outline: 2px solid ${ink}; outline-offset: 2px; }
        @media (prefers-reduced-motion: reduce) { .obs-in { animation: none; } }
      `}</style>

      <div className="mx-auto max-w-5xl">
        <header className="max-w-2xl">
          <p className="text-[11px] font-bold uppercase tracking-[0.16em]" style={{ color: quiet }}>
            Invitation
          </p>
          <h1
            className="mt-2 text-[30px] font-bold leading-[1.1] tracking-[-0.02em] sm:text-[38px]"
            style={{ fontFamily: brand.fontHeading }}
          >
            {scenario === "missing" ? "This link does not open an event" : EVENT.title}
          </h1>
          <p className="mt-3 text-[15px] leading-relaxed" style={{ color: quiet }}>
            {scenario === "missing"
              ? "Nothing here to answer."
              : "Read the details, then answer below. No account, no password, under a minute."}
          </p>
        </header>

        <div className="mt-8" style={{ borderTop: rule2 }} />

        {scenario === "loading" ? (
          <div className="mt-8 grid gap-10 lg:grid-cols-12" aria-busy="true">
            <div className="lg:col-span-7">
              <div className="h-4 w-40" style={{ backgroundColor: "rgba(17,17,17,0.12)" }} />
              <div className="mt-5 space-y-px" style={{ border: rule2 }}>
                {[0, 1, 2, 3].map((i) => (
                  <div
                    key={i}
                    className="h-11"
                    style={{
                      backgroundColor: i % 2 ? "rgba(17,17,17,0.05)" : "rgba(17,17,17,0.09)",
                    }}
                  />
                ))}
              </div>
              <div className="mt-6 h-3 w-full" style={{ backgroundColor: "rgba(17,17,17,0.09)" }} />
              <div className="mt-2 h-3 w-4/5" style={{ backgroundColor: "rgba(17,17,17,0.09)" }} />
            </div>
            <div className="lg:col-span-5">
              <div
                className="h-[320px]"
                style={{ border: rule2, backgroundColor: "rgba(17,17,17,0.04)" }}
              />
            </div>
            <p className="text-[13px] lg:col-span-12" style={{ color: quiet }}>
              Opening the invitation.
            </p>
          </div>
        ) : scenario === "missing" ? (
          <div className="mt-8 max-w-2xl" style={{ border: rule2 }}>
            <Empty
              title="We cannot find that event"
              description="The organiser may have deleted it, or the link was copied without its full code. Ask whoever invited you to send the link again."
            />
          </div>
        ) : (
          <div className="mt-8 grid gap-10 lg:grid-cols-12 lg:gap-12">
            {/* Event details */}
            <section className="lg:col-span-7">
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
                            border: "2px solid " + (rsvpsClosed ? accent : ink),
                            color: rsvpsClosed ? accent : ink,
                          }}
                        >
                          {rsvpsClosed ? (
                            <X size={13} aria-hidden="true" />
                          ) : (
                            <Check size={13} aria-hidden="true" />
                          )}
                          {rsvpsClosed ? "Closed" : "Open"}
                        </span>
                      </TD>
                    </TR>
                  </TBody>
                </Table>
              </div>

              <h3
                className="mt-7 text-[11px] font-bold uppercase tracking-[0.14em]"
                style={{ color: quiet }}
              >
                About this event
              </h3>
              {EVENT.description.split("\n\n").map((p, i) => (
                <p key={i} className="mt-3 max-w-[64ch] text-[15px] leading-[1.6]">
                  {p}
                </p>
              ))}
            </section>

            {/* RSVP panel */}
            <section className="lg:col-span-5">
              <div style={{ border: rule2 }}>
                <div
                  className="px-5 py-4"
                  style={{ borderBottom: rule2, backgroundColor: ink, color: paper }}
                >
                  <h2
                    className="text-[19px] font-bold tracking-[-0.01em]"
                    style={{ fontFamily: brand.fontHeading }}
                  >
                    {phase === "saved"
                      ? wasUpdate
                        ? "Answer updated"
                        : "Answer received"
                      : rsvpsClosed
                        ? "RSVPs are closed"
                        : "Your answer"}
                  </h2>
                </div>

                {rsvpsClosed ? (
                  <div className="px-5 py-6">
                    <p className="text-[15px] leading-relaxed">
                      {scenario === "started"
                        ? "This event started on " +
                          EVENT.date_label +
                          " at " +
                          EVENT.time_label +
                          " " +
                          EVENT.timezone_label +
                          ", so answers are no longer taken."
                        : "The organiser stopped taking answers for this event. New answers and changes cannot be accepted."}
                    </p>
                    <p className="mt-4 text-[13px] leading-relaxed" style={{ color: quiet }}>
                      Still want to come? Contact the organiser directly, the way you were sent this
                      link.
                    </p>
                  </div>
                ) : phase === "saved" ? (
                  <div className="obs-in px-5 py-6">
                    <p className="flex gap-2 text-[15px] leading-relaxed">
                      <CheckCircle size={18} aria-hidden="true" className="mt-0.5 shrink-0" />
                      <span>
                        {wasUpdate
                          ? "We replaced your earlier answer for this email. The organiser sees only the new one."
                          : "The organiser has your answer. Nothing else to do."}
                      </span>
                    </p>
                    <dl
                      className="mt-5 text-[14px]"
                      style={{ borderTop: hair, fontVariantNumeric: "tabular-nums" }}
                    >
                      {[
                        ["Name", name],
                        ["Email", email],
                        ["Response", response],
                        ["Extra guests", response === "Yes" ? extras : "0"],
                      ].map(([k, v]) => (
                        <div
                          key={k}
                          className="flex justify-between gap-4 py-2.5"
                          style={{ borderBottom: hair }}
                        >
                          <dt className="text-[13px] font-semibold" style={{ color: quiet }}>
                            {k}
                          </dt>
                          <dd className="text-right">{v}</dd>
                        </div>
                      ))}
                    </dl>
                    <Button
                      type="button"
                      className="obs-focus mt-5 h-11 w-full rounded-none border-2 bg-transparent text-[14px] font-bold"
                      style={{ borderColor: ink, color: ink, backgroundColor: "transparent" }}
                      onClick={() => setPhase("form")}
                    >
                      Change my answer
                    </Button>
                  </div>
                ) : (
                  <form className="px-5 py-5" onSubmit={submit} noValidate>
                    {saveError ? (
                      <div
                        className="obs-in mb-5 px-3 py-3"
                        role="alert"
                        style={{ border: "2px solid " + accent }}
                      >
                        <p
                          className="flex gap-2 text-[14px] leading-snug"
                          style={{ color: accent }}
                        >
                          <AlertCircle size={16} aria-hidden="true" className="mt-0.5 shrink-0" />
                          <span>{saveError}</span>
                        </p>
                      </div>
                    ) : null}

                    <div>
                      <Label htmlFor="rsvp-name" className={labelCls}>
                        Your name
                      </Label>
                      <Input
                        id="rsvp-name"
                        value={name}
                        onChange={(e) => setName(e.target.value)}
                        maxLength={120}
                        aria-invalid={errors.name ? "true" : undefined}
                        aria-describedby={errors.name ? "err-name" : undefined}
                        className={"obs-focus mt-1.5 " + fieldCls}
                        style={{
                          borderColor: errors.name ? accent : ink,
                          borderRadius: brand.radius,
                        }}
                      />
                      <FieldError id="err-name">{errors.name}</FieldError>
                    </div>

                    <div className="mt-4">
                      <Label htmlFor="rsvp-email" className={labelCls}>
                        Email
                      </Label>
                      <p className="mt-1 text-[12.5px] leading-snug" style={{ color: quiet }}>
                        Answered before? Use the same address and your new answer replaces the old
                        one.
                      </p>
                      <Input
                        id="rsvp-email"
                        type="email"
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                        aria-invalid={errors.email ? "true" : undefined}
                        aria-describedby={errors.email ? "err-email" : undefined}
                        className={"obs-focus mt-1.5 " + fieldCls}
                        style={{
                          borderColor: errors.email ? accent : ink,
                          borderRadius: brand.radius,
                        }}
                      />
                      <FieldError id="err-email">{errors.email}</FieldError>
                    </div>

                    <fieldset className="mt-5 border-0 p-0">
                      <legend className={labelCls + " mb-1.5"}>Are you coming?</legend>
                      <div
                        className="grid grid-cols-3"
                        style={{ border: "2px solid " + (errors.response ? accent : ink) }}
                        aria-describedby={errors.response ? "err-response" : undefined}
                      >
                        {RESPONSES.map((opt, i) => {
                          const sel = response === opt;
                          return (
                            <div key={opt} className="relative">
                              <input
                                id={"rsvp-r-" + opt}
                                type="radio"
                                name="response"
                                value={opt}
                                checked={sel}
                                onChange={() => {
                                  setResponse(opt);
                                  if (opt !== "Yes") setExtras("0");
                                  setErrors((p) => ({
                                    ...p,
                                    response: undefined,
                                    capacity: undefined,
                                  }));
                                }}
                                className="peer sr-only"
                              />
                              <label
                                htmlFor={"rsvp-r-" + opt}
                                className="flex h-12 cursor-pointer select-none items-center justify-center gap-1.5 text-[14px] font-bold peer-focus-visible:outline peer-focus-visible:outline-2 peer-focus-visible:-outline-offset-4"
                                style={{
                                  backgroundColor: sel ? ink : "transparent",
                                  color: sel ? paper : ink,
                                  borderLeft: i ? "2px solid " + ink : "none",
                                  outlineColor: sel ? paper : ink,
                                  transition: "background-color 140ms ease, color 140ms ease",
                                }}
                              >
                                {sel ? <Check size={14} aria-hidden="true" /> : null}
                                {opt}
                              </label>
                            </div>
                          );
                        })}
                      </div>
                      <FieldError id="err-response">{errors.response}</FieldError>
                    </fieldset>

                    {response === "Yes" ? (
                      <div className="obs-in mt-4">
                        <Label htmlFor="rsvp-extras" className={labelCls}>
                          Extra guests
                        </Label>
                        <p className="mt-1 text-[12.5px] leading-snug" style={{ color: quiet }}>
                          People coming with you, up to five.
                        </p>
                        <Select
                          id="rsvp-extras"
                          value={extras}
                          onChange={(e) => {
                            setExtras(e.target.value);
                            setErrors((p) => ({ ...p, capacity: undefined }));
                          }}
                          options={EXTRA_OPTIONS}
                          className={"obs-focus mt-1.5 " + fieldCls}
                          style={{
                            borderColor: ink,
                            borderRadius: brand.radius,
                            fontVariantNumeric: "tabular-nums",
                          }}
                        />
                      </div>
                    ) : null}

                    {errors.capacity ? (
                      <div
                        className="obs-in mt-5 px-3 py-3"
                        role="alert"
                        style={{ border: "2px solid " + accent }}
                      >
                        <p
                          className="flex items-center gap-2 text-[15px] font-bold"
                          style={{ color: accent }}
                        >
                          <AlertCircle size={16} aria-hidden="true" className="shrink-0" />
                          This event is full
                        </p>
                        <p className="mt-1.5 text-[13.5px] leading-snug" style={{ color: ink }}>
                          There is no room left for another Yes. No and Maybe are still accepted,
                          and the organiser will see them.
                        </p>
                      </div>
                    ) : null}

                    <Button
                      type="submit"
                      disabled={phase === "saving"}
                      className="obs-focus mt-6 h-12 w-full rounded-none border-2 text-[15px] font-bold disabled:opacity-60"
                      style={{ backgroundColor: ink, borderColor: ink, color: paper }}
                    >
                      {phase === "saving" ? "Sending your answer" : "Send my answer"}
                    </Button>
                    <p className="mt-3 text-[12.5px] leading-snug" style={{ color: quiet }}>
                      Only the organiser of this event sees your name and email.
                    </p>
                  </form>
                )}
              </div>
            </section>
          </div>
        )}

        <div className="mt-12" style={{ borderTop: rule2 }}>
          <div className="flex flex-wrap items-center gap-x-2 gap-y-2 pt-3">
            <span
              className="mr-1 text-[11px] font-bold uppercase tracking-[0.14em]"
              style={{ color: quiet }}
            >
              Preview state
            </span>
            {SCENARIOS.map((s) => {
              const on = scenario === s.key;
              return (
                <button
                  key={s.key}
                  type="button"
                  aria-pressed={on}
                  onClick={() => switchScenario(s.key)}
                  className="obs-focus px-2.5 py-1.5 text-[12.5px] font-semibold"
                  style={{
                    border: "2px solid " + ink,
                    backgroundColor: on ? ink : "transparent",
                    color: on ? paper : ink,
                  }}
                >
                  {s.label}
                </button>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
