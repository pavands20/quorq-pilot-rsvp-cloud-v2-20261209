import { NavLink, Navigate, Outlet, Route, Routes } from "react-router-dom";

import SignIn from "@/screens/SignIn";
import Events from "@/screens/Events";
import EventForm from "@/screens/EventForm";
import EventDetail from "@/screens/EventDetail";
import PublicEvent from "@/screens/PublicEvent";
import { getSessionToken } from "@/lib/api";

// Organiser pages require a valid session (AC-006, NFR-005): without one, every
// route behind this guard sends the visitor back to sign in instead of rendering.
function RequireSession() {
  if (!getSessionToken()) return <Navigate to="/sign-in" replace />;
  return <Outlet />;
}

const navLinkClass = ({ isActive }: { isActive: boolean }) =>
  [
    "block rounded-[var(--brand-radius)] px-3 py-2 text-sm font-medium transition-colors",
    isActive ? "bg-[var(--brand-hover)] text-[var(--brand-fg)]" : "text-[var(--brand-fg-muted)]",
  ].join(" ");

// The screens behind sign-in render inside the side menu. Login and the other
// screens shown before sign-in render on their own, with no menu around them.
function Shell() {
  return (
    <div className="flex min-h-screen">
      <aside
        className="w-56 shrink-0 border-r p-4"
        style={{
          backgroundColor: "var(--brand-surface)",
          borderColor: "var(--brand-border)",
        }}
      >
        <p
          className="mb-4 px-3 text-sm font-semibold"
          style={{ fontFamily: "var(--brand-font-heading)" }}
        >
          {"Event RSVP App: Requirements Version (2)"}
        </p>
        <nav className="flex flex-col gap-1">
          <NavLink to="/events" className={navLinkClass}>
            {"My Events"}
          </NavLink>
          <NavLink to="/event-form" className={navLinkClass}>
            {"Event Form"}
          </NavLink>
          <NavLink to="/event-detail" className={navLinkClass}>
            {"Event Dashboard"}
          </NavLink>
          <NavLink to="/public-event" className={navLinkClass}>
            {"Public Event Page"}
          </NavLink>
        </nav>
      </aside>
      <main className="flex-1 overflow-auto">
        <Outlet />
      </main>
    </div>
  );
}

export default function App() {
  return (
    <Routes>
      <Route path="/sign-in" element={<SignIn />} />
      <Route element={<Shell />}>
        <Route path="/public-event" element={<PublicEvent />} />
        <Route element={<RequireSession />}>
          <Route path="/events" element={<Events />} />
          <Route path="/event-form" element={<EventForm />} />
          <Route path="/event-detail" element={<EventDetail />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/sign-in" replace />} />
    </Routes>
  );
}
