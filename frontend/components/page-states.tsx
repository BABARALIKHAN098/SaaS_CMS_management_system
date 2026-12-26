"use client";

import Link from "next/link";
import { useEffect } from "react";
import { PortalIcon } from "./portal-icon";
import type { ReactNode } from "react";
import { LoadingSkeleton } from "./dashboard-panels";

export function LoadingState({ label = "Loading content" }: { label?: string }) {
  return <section className="panel" aria-label={label}><LoadingSkeleton /></section>;
}

export function EmptyState({ children }: { children: ReactNode }) {
  return <section className="panel empty-state"><PortalIcon name="empty" className="empty-state-mark" /><h2>Nothing here yet</h2><p>{children}</p></section>;
}

export function ErrorState({ onRetry }: { onRetry: () => void }) {
  return <section className="panel" role="alert"><h2>We could not load this page</h2><p>Please check your connection and try again.</p><button className="retry" onClick={onRetry}>Retry</button></section>;
}

export function SessionExpiredState() {
  return <section className="panel empty-state" role="status"><PortalIcon name="empty" className="empty-state-mark" /><h1>Your session expired</h1><p>Sign in again to continue.</p><Link href="/login">Sign in</Link></section>;
}

export function NotFoundState({ href = "/courses" }: { href?: string } = {}) {
  return <section className="panel not-found" role="status"><PortalIcon name="empty" className="empty-state-mark" /><h1>We could not find that page</h1><p>This item may have been removed or is not available to your account.</p><Link href={href}>Back to courses</Link></section>;
}

export function BackLink({ href, children = "Back" }: { href: string; children?: ReactNode }) {
  return <Link className="back-link" href={href}>← {children}</Link>;
}

export function usePageTitle(title: string) {
  useEffect(() => {
    document.title = `${title} | Student Portal`;
  }, [title]);
}
