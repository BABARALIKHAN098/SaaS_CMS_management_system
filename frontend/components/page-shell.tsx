"use client";

import Link from "next/link";
import { useRef, useState, type ReactNode } from "react";
import { ColorModeToggle } from "./color-mode-toggle";
import { useAuth, useTheme } from "./providers";

const navigation = [
  ["/dashboard", "Home"],
  ["/courses", "Courses"],
  ["/attendance", "Attendance"],
  ["/timetable", "Timetable"],
  ["/exams", "Exams"],
  ["/assignments", "Assignments"],
  ["/profile", "Profile"],
];

export function PageShell({ children }: { children: ReactNode }) {
  const auth = useAuth();
  const theme = useTheme();
  const [menuOpen, setMenuOpen] = useState(false);
  const drawer = useRef<HTMLDialogElement>(null);

  return (
    <div className="portal-shell">
      <header className="topbar">
        <button type="button" className="mobile-menu-toggle" aria-haspopup="dialog" onClick={() => drawer.current?.showModal()}>
          Menu
        </button>
        <Link className="brand" href="/dashboard">
          <span className="brand-mark" aria-hidden="true">{theme?.name?.charAt(0) ?? "S"}</span>
          <span>{theme?.name ?? "Student Portal"}</span>
        </Link>
        <nav aria-label="Primary navigation" className="topnav">
          {navigation.map(([href, label]) => <Link key={href} href={href}>{label}</Link>)}
        </nav>
        <ColorModeToggle />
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
      <dialog ref={drawer} className="mobile-navigation" aria-label="Student portal menu">
        <button type="button" className="mobile-menu-toggle" onClick={() => drawer.current?.close()}>
          Close menu
        </button>
        <nav aria-label="Primary navigation">
          {navigation.map(([href, label]) => (
            <Link key={href} href={href} onClick={() => drawer.current?.close()}>{label}</Link>
          ))}
        </nav>
      </dialog>
      <main className="page-content">{children}</main>
    </div>
  );
}
