// @ts-nocheck -- generated from the approved design under its JS runtime contract; not hand-written TypeScript.

import React from "react";

import { api } from "@/api/client";
import { brand } from "@/lib/brand";
import { setSessionToken } from "@/lib/api";
import { useNavigate } from "@/lib/navigate";

const PRODUCT = "Event RSVP";

// The signup route's 400 and 409 responses carry no typed body (see schema.ts), but
// FastAPI's default handler still sends `{ "detail": "<message>" }`, and app/errors.py
// always names the invalid field in that message. Showing it under the matching field
// needs no more than looking for that word in the text.
function signupErrorMessage(error) {
  if (error && typeof error === "object" && typeof error.detail === "string") {
    return error.detail;
  }
  return "Something went wrong. Please try again.";
}
const mix = (colour, percent) => `color-mix(in srgb, ${colour} ${percent}%, transparent)`;

const ACCOUNT_RULES = [
  {
    rule: "Password length",
    scope: "Sign-up",
    setting: "8 characters",
    reviewed: "02 Nov 2026",
    state: "Enforced",
  },
  {
    rule: "Password storage",
    scope: "All accounts",
    setting: "Hashed only",
    reviewed: "02 Nov 2026",
    state: "Enforced",
  },
  {
    rule: "One account per email",
    scope: "Sign-up",
    setting: "1 account",
    reviewed: "02 Nov 2026",
    state: "Enforced",
  },
  {
    rule: "Session expiry",
    scope: "Organiser pages",
    setting: "14 days",
    reviewed: "24 Nov 2026",
    state: "Enforced",
  },
  {
    rule: "Password reset by email",
    scope: "Sign-in",
    setting: "Not available",
    reviewed: "24 Nov 2026",
    state: "Not in this version",
  },
];

export default function Screen() {
  const navigate = useNavigate();
  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [signedIn, setSignedIn] = React.useState(false);
  const [mode, setMode] = React.useState("signin");
  const [showPassword, setShowPassword] = React.useState(false);
  const [emailError, setEmailError] = React.useState("");
  const [passwordError, setPasswordError] = React.useState("");
  const [formError, setFormError] = React.useState("");
  const [submitting, setSubmitting] = React.useState(false);
  const rule = `2px solid ${brand.primaryColor}`;
  const field = { border: rule, borderRadius: brand.radius, height: 44 };
  const signingUp = mode === "signup";

  const submit = async (e) => {
    e.preventDefault();
    if (!signingUp) {
      setEmailError("");
      setPasswordError("");
      setFormError("");
      setSubmitting(true);
      const { data, error } = await api.POST("/auth/signin", {
        body: { email: email.trim(), password },
      });
      setSubmitting(false);

      if (error) {
        // Never names which of email/password was wrong (AC-005, NFR-006): the
        // backend's message is already the same generic text for both cases.
        setFormError(signupErrorMessage(error));
        return;
      }

      setSessionToken(data.token);
      setSignedIn(true);
      return;
    }

    setEmailError("");
    const passwordProblem = password.length < 8 ? "Your password needs at least 8 characters." : "";
    setPasswordError(passwordProblem);
    if (passwordProblem) return;

    setSubmitting(true);
    const { data, error, response } = await api.POST("/auth/signup", {
      body: { email: email.trim(), password },
    });
    setSubmitting(false);

    if (error) {
      const message = signupErrorMessage(error);
      if (response.status === 409 || /email/i.test(message)) setEmailError(message);
      else setPasswordError(message);
      return;
    }

    setSessionToken(data.token);
    setSignedIn(true);
  };

  return (
    <div
      className="flex min-h-screen flex-col bg-white"
      style={{ color: brand.primaryColor, fontFamily: brand.fontBody }}
    >
      <header
        className="flex items-center justify-between px-10 py-5"
        style={{ borderBottom: rule }}
      >
        <p className="text-lg font-bold tracking-tight" style={{ fontFamily: brand.fontHeading }}>
          {PRODUCT}
        </p>
        <p className="text-xs font-semibold uppercase tracking-[0.18em]">Organiser access</p>
      </header>

      <div className="grid flex-1 grid-cols-[440px_minmax(0,1fr)]">
        <main className="flex flex-col justify-center px-10 py-12" style={{ borderRight: rule }}>
          <h1
            className="text-4xl font-bold tracking-tight"
            style={{ fontFamily: brand.fontHeading }}
          >
            {signingUp ? "Create an account" : "Sign in"}
          </h1>
          <p className="mt-2 text-sm" style={{ color: brand.neutralColor }}>
            {signingUp
              ? "Email and a password of 8 characters or more. That is all an organiser account needs."
              : "Organisers sign in here to manage events. Guests with an event link never need an account."}
          </p>
          {signedIn ? (
            <div
              role="status"
              className="mt-10 px-4 py-3 text-sm font-semibold"
              style={{ border: rule }}
            >
              <p>
                {signingUp ? "Account created for " : "Signed in as "}
                {email.trim()}. Your session lasts 14 days or until you sign out.
              </p>
              <button
                type="button"
                onClick={() => navigate("events")}
                className="mt-3 h-11 w-full text-sm font-bold uppercase tracking-[0.16em] text-white"
                style={{ backgroundColor: brand.primaryColor, borderRadius: brand.radius }}
              >
                Go to my events
              </button>
            </div>
          ) : (
            <form className="mt-10 space-y-5" onSubmit={submit}>
              {!signingUp && formError ? (
                <p
                  role="alert"
                  className="px-4 py-3 text-sm font-semibold"
                  style={{ border: rule, color: brand.accentColor }}
                >
                  {formError}
                </p>
              ) : null}
              <div className="space-y-2">
                <label
                  htmlFor="corp-email"
                  className="block text-[11px] font-bold uppercase tracking-[0.16em]"
                >
                  Email
                </label>
                <input
                  id="corp-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => {
                    setEmail(e.target.value);
                    setEmailError("");
                  }}
                  aria-invalid={emailError ? true : undefined}
                  aria-describedby={emailError ? "corp-email-error" : undefined}
                  className="w-full bg-white px-3 text-sm outline-none focus:ring-2"
                  style={field}
                />
                {emailError ? (
                  <p
                    id="corp-email-error"
                    className="text-xs font-semibold"
                    style={{ color: brand.accentColor }}
                  >
                    {emailError}
                  </p>
                ) : null}
              </div>
              <div className="space-y-2">
                <div className="flex justify-between">
                  <label
                    htmlFor="corp-password"
                    className="block text-[11px] font-bold uppercase tracking-[0.16em]"
                  >
                    Password
                  </label>
                  <button
                    type="button"
                    onClick={() => setShowPassword((v) => !v)}
                    aria-pressed={showPassword}
                    className="text-[11px] font-bold uppercase tracking-[0.16em] underline"
                  >
                    {showPassword ? "Hide" : "Show"}
                  </button>
                </div>
                <input
                  id="corp-password"
                  type={showPassword ? "text" : "password"}
                  required
                  value={password}
                  onChange={(e) => {
                    setPassword(e.target.value);
                    setPasswordError("");
                  }}
                  aria-invalid={passwordError ? true : undefined}
                  aria-describedby={
                    passwordError
                      ? "corp-password-error"
                      : signingUp
                        ? "corp-password-hint"
                        : undefined
                  }
                  className="w-full bg-white px-3 text-sm outline-none focus:ring-2"
                  style={field}
                />
                {passwordError ? (
                  <p
                    id="corp-password-error"
                    className="text-xs font-semibold"
                    style={{ color: brand.accentColor }}
                  >
                    {passwordError}
                  </p>
                ) : signingUp ? (
                  <p
                    id="corp-password-hint"
                    className="text-xs"
                    style={{ color: brand.neutralColor }}
                  >
                    At least 8 characters. We store it hashed and never show it again.
                  </p>
                ) : null}
              </div>
              <button
                type="submit"
                disabled={submitting}
                className="h-11 w-full text-sm font-bold uppercase tracking-[0.16em] text-white disabled:opacity-60"
                style={{ backgroundColor: brand.primaryColor, borderRadius: brand.radius }}
              >
                {submitting ? "Please wait..." : signingUp ? "Create account" : "Sign in"}
              </button>
              <button
                type="button"
                onClick={() => {
                  setMode(signingUp ? "signin" : "signup");
                  setEmailError("");
                  setPasswordError("");
                }}
                className="h-11 w-full text-sm font-bold uppercase tracking-[0.16em]"
                style={{ border: rule, borderRadius: brand.radius }}
              >
                {signingUp ? "I already have an account" : "Create an organiser account"}
              </button>
            </form>
          )}
        </main>

        <section aria-label="Account and session rules" className="px-10 py-12">
          <div className="flex items-baseline justify-between pb-3" style={{ borderBottom: rule }}>
            <h2 className="text-sm font-bold uppercase tracking-[0.16em]">
              Account and session rules
            </h2>
            <p className="text-xs tabular-nums" style={{ color: brand.neutralColor }}>
              Version 1.0, reviewed 24 Nov 2026
            </p>
          </div>
          <table className="w-full text-sm">
            <thead>
              <tr
                className="text-left text-[11px] uppercase tracking-[0.14em]"
                style={{ color: brand.neutralColor }}
              >
                <th scope="col" className="py-2 font-bold">
                  Rule
                </th>
                <th scope="col" className="py-2 font-bold">
                  Applies to
                </th>
                <th scope="col" className="py-2 text-right font-bold">
                  Setting
                </th>
                <th scope="col" className="py-2 text-right font-bold">
                  Reviewed
                </th>
                <th scope="col" className="py-2 text-right font-bold">
                  State
                </th>
              </tr>
            </thead>
            <tbody>
              {ACCOUNT_RULES.map((row) => (
                <tr
                  key={row.rule}
                  style={{ borderTop: `1px solid ${mix(brand.primaryColor, 18)}` }}
                >
                  <td className="py-2.5 font-semibold">{row.rule}</td>
                  <td className="py-2.5">{row.scope}</td>
                  <td className="py-2.5 text-right tabular-nums">{row.setting}</td>
                  <td className="py-2.5 text-right tabular-nums">{row.reviewed}</td>
                  <td className="py-2.5 text-right">
                    <span className="inline-flex items-center gap-2 text-xs font-bold uppercase tracking-wider">
                      <span
                        aria-hidden
                        className="h-2 w-2"
                        style={{
                          backgroundColor:
                            row.state === "Enforced" ? brand.primaryColor : brand.accentColor,
                        }}
                      />
                      {row.state}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-10 pt-3 text-xs" style={{ borderTop: rule, color: brand.neutralColor }}>
            Guest names and emails are visible only to the organiser who owns the event, and are
            deleted with it. Have an event link?{" "}
            <button
              type="button"
              onClick={() => navigate("public-event")}
              className="font-semibold underline"
              style={{ color: brand.primaryColor }}
            >
              Open the event page without an account
            </button>
            .
          </p>
        </section>
      </div>
    </div>
  );
}
