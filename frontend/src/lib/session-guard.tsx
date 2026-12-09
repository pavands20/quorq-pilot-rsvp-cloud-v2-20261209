import React from "react";
import { Navigate, Outlet } from "react-router-dom";

import { api } from "@/api/client";
import { clearSessionToken, getSessionToken } from "@/lib/api";

/**
 * Organiser pages (My Events, Event Detail, Event Form) render only behind a
 * valid session. With no token at all the visitor is sent to sign in right
 * away (AC-007). With a token, `/auth/me` is the one call that tells us
 * whether the session is still valid: if the backend refuses it the session
 * has expired or was revoked, so the token is dropped and the visitor is
 * asked to sign in again (AC-008, NFR-005).
 */
export function RequireSession() {
  const token = getSessionToken();
  const [state, setState] = React.useState<"checking" | "valid" | "invalid">(
    token ? "checking" : "invalid",
  );

  React.useEffect(() => {
    if (!token) return;
    let active = true;
    api.GET("/auth/me").then(({ error }) => {
      if (!active) return;
      if (error) {
        clearSessionToken();
        setState("invalid");
      } else {
        setState("valid");
      }
    });
    return () => {
      active = false;
    };
  }, [token]);

  if (state === "checking") return null;
  if (state === "invalid") return <Navigate to="/sign-in" replace />;
  return <Outlet />;
}
