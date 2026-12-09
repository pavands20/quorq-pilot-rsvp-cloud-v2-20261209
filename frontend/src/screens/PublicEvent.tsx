// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.
import React from "react";
import { useSearchParams } from "react-router-dom";
import { DateTime } from "luxon";

import * as UI from "@/lib/ui";
import { Icons } from "@/lib/icons";
import { brand } from "@/lib/brand";
import { api } from "@/api/client";

const { Table, THead, TBody, TR, TH, TD, Empty } = UI;

const { Check, X, AlertCircle } = Icons;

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
          </div>
        )}
      </div>
    </div>
  );
}
