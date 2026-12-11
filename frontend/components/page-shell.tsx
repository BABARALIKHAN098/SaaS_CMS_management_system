"use client";

import Link from "next/link";
import { useState, type ReactNode } from "react";
import { useAuth, useTheme } from "./providers";

export function PageShell({ children }: { children: ReactNode }) {
  const auth = useAuth();
  const theme = useTheme();
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <div className="portal-shell">
      <header className="topbar">
        <Link className="brand" href="/dashboard">
          <span className="brand-mark" aria-hidden="true">{theme?.name?.charAt(0) ?? "S"}</span>
          <span>{theme?.name ?? "Student Portal"}</span>
        </Link>
        <nav aria-label="Primary navigation" className="topnav">
          <Link href="/dashboard">Home</Link>
          <Link href="/courses">Courses</Link>
          <Link href="/attendance">Attendance</Link>
          <Link href="/timetable">Timetable</Link>
          <Link href="/exams">Exams</Link>
          <Link href="/assignments">Assignments</Link>
          <Link href="/profile">Profile</Link>
        </nav>
        <div className="account">
          <button
            type="button"
            className="account-button"
            aria-expanded={menuOpen}
            aria-haspopup="menu"
            onClick={() => setMenuOpen((open) => !open)}
          >
            Account
          </button>
          {menuOpen && (
            <div className="account-menu" role="menu">
              <button type="button" role="menuitem" onClick={() => void auth.signOut()}>
                Sign out
              </button>
            </div>
          )}
        </div>
      </header>
      <main className="page-content">{children}</main>
    </div>
  );
}
