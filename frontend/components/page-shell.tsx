"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useRef, useState, type ReactNode } from "react";
import { ColorModeToggle } from "./color-mode-toggle";
import { NotificationsMenu } from "./notifications-menu";
import { TenantMark } from "./tenant-mark";
import { getEnabledModules } from "../lib/api/client";
import { useResource } from "./use-resource";
import { useAuth, useTheme } from "./providers";

const navigation = [
  { label: "Student portal", links: [["/dashboard", "Home"], ["/profile", "Profile"], ["/fees", "Fees and Ledger"], ["/events", "Events"], ["/announcements", "Announcements"], ["/calendar", "Academic Calendar"]] },
  { label: "Services", links: [["/help-desk", "Help Desk"], ["/contacts", "Office Contacts"], ["/library", "Library Search"]] },
  { label: "Learning", links: [["/courses", "Courses"], ["/assignments", "Assignments"], ["/grades", "Grades"], ["/results", "Results"], ["/attendance", "Attendance"], ["/exams", "Exams"], ["/timetable", "Timetable"]] },
];

function Navigation({ onNavigate, libraryEnabled }: { onNavigate?: () => void; libraryEnabled: boolean }) {
  const pathname = usePathname();
  return (
    <nav aria-label="Primary navigation" className="portal-navigation">
      {navigation.map(({ label, links }) => (
        <section key={label} aria-label={label}>
          <p>{label}</p>
          {links.map(([href, title]) => (
            <Link key={href} href={href} onClick={onNavigate}
              aria-current={pathname === href ? "page" : pathname.startsWith(href + "/") ? "location" : undefined}>
              {title}
            </Link>
          ))}
        </section>
      ))}
    </nav>
  );
}

export function PageShell({ children }: { children: ReactNode }) {
  const auth = useAuth();
  const pathname = usePathname();
  const parent = navigation.flatMap(({ links }) => links).find(([href]) => pathname.startsWith(href + "/"));
  const theme = useTheme();
  const modules = useResource(getEnabledModules, undefined, false, auth.status === "signed-in");
  const libraryEnabled = modules.data?.enabled.includes("library") ?? false;
  const [navigationOpen, setNavigationOpen] = useState(true);
  const drawer = useRef<HTMLDialogElement>(null);
  const account = useRef<HTMLDialogElement>(null);
  const name = theme?.name ?? "Student Portal";
  const initials = auth.profile?.full_name.trim().split(/\s+/).slice(0, 2).map((part) => part[0]).join("");

  return (
    <div className={navigationOpen ? "portal-shell" : "portal-shell navigation-collapsed"}>
      <header className="topbar">
        <button type="button" className="mobile-menu-toggle" aria-haspopup="dialog" onClick={() => drawer.current?.showModal()}>Menu</button>
        <button type="button" className="desktop-menu-toggle" aria-expanded={navigationOpen} aria-controls="desktop-navigation" onClick={() => setNavigationOpen((open) => !open)}>Menu</button>
        <Link className="brand" href="/dashboard"><TenantMark name={name} logo={theme?.logo_url} /><span>{name}</span></Link>
        <Link className="topbar-home" href="/dashboard">Home</Link>
        <ColorModeToggle persist={auth.status === "signed-in"} />
        <NotificationsMenu />
        <button type="button" className="account-button" aria-haspopup="dialog" aria-label={initials ? `${initials} Account` : "Account"} onClick={() => account.current?.showModal()}>
          <span aria-hidden="true">{initials || "Account"}</span>
        </button>
      </header>
      <div className="portal-layout">
        <aside id="desktop-navigation" className="desktop-navigation" hidden={!navigationOpen}><Navigation libraryEnabled={libraryEnabled} /></aside>
        <main className="page-content" id="main-content">
          {parent && <nav className="breadcrumbs" aria-label="Breadcrumb"><Link href="/dashboard">Home</Link><span aria-hidden="true"> / </span><Link href={parent[0]}>{parent[1]}</Link></nav>}
          {children}
        </main>
      </div>
      <dialog ref={drawer} className="mobile-navigation" aria-label="Student portal menu">
        <button type="button" className="button button-secondary" onClick={() => drawer.current?.close()}>Close menu</button>
        <Navigation libraryEnabled={libraryEnabled} onNavigate={() => drawer.current?.close()} />
      </dialog>
      <dialog ref={account} className="account-dialog" aria-label="Account">
        {auth.profile && <p>{auth.profile.full_name}</p>}
        <div role="menu" aria-label="Account actions">
          <button type="button" className="button button-danger" role="menuitem" onClick={() => { account.current?.close(); void auth.signOut(); }}>Sign out</button>
        </div>
        <button type="button" className="button button-secondary" onClick={() => account.current?.close()}>Close</button>
      </dialog>
    </div>
  );
}
