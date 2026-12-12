"use client";

import { useEffect, useState } from "react";
import { EmptyState, ErrorState, LoadingState, SessionExpiredState, usePageTitle } from "../../components/page-states";
import { ProfileContent } from "../../components/student-content";
import { PageShell } from "../../components/page-shell";
import { useAuth } from "../../components/providers";
import { getProfile } from "../../lib/api/client";
import type { MeProfile } from "../../lib/api/generated";

export default function ProfilePage() {
  usePageTitle("My Profile");
  const auth = useAuth();
  const [fetchedProfile, setFetchedProfile] = useState<MeProfile | null>(null);
  const [fetchStatus, setFetchStatus] = useState<"loading" | "success" | "error">("loading");

  useEffect(() => {
    if (auth.status !== "signed-in") return;
    if (auth.profile) return;
    let active = true;
    getProfile().then((data) => {
      if (active) {
        setFetchedProfile(data);
        setFetchStatus("success");
      }
    }).catch(() => {
      if (active) setFetchStatus("error");
    });
    return () => { active = false; };
  }, [auth.profile, auth.status]);

  const profile = auth.profile ?? fetchedProfile;
  const status = auth.profile ? "success" : fetchStatus;

  if (auth.sessionExpired) return <PageShell><SessionExpiredState /></PageShell>;
  return (
    <PageShell>
      <header className="profile-heading"><div className="avatar" aria-hidden="true">{profile?.full_name.charAt(0) ?? "S"}</div><div><p className="eyebrow">Account</p><h1>My Profile</h1></div></header>
      {status === "loading" && <LoadingState />}
      {status === "error" && <ErrorState onRetry={() => {
        setFetchStatus("loading");
        void getProfile().then((data) => { setFetchedProfile(data); setFetchStatus("success"); }).catch(() => setFetchStatus("error"));
      }} />}
      {status === "success" && !profile && <EmptyState>Profile details are not available.</EmptyState>}
      {status === "success" && profile && <ProfileContent profile={profile} />}
    </PageShell>
  );
}
