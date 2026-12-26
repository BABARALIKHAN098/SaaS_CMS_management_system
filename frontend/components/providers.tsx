"use client";

import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import type { PublicTenantBranding } from "../lib/api/generated";
import {
  facultyProfile, getRefreshedIdentity,
  getPublicBranding,
  getProfile,
  getTheme,
  login,
  logout,
  silentRefresh,
} from "../lib/api/client";
import type { MeProfile } from "../lib/api/generated";
import { buildBrandColors } from "../lib/brand-color";
import { getTenantSlug } from "../lib/tenant";
import { sanitizeReturnTo } from "../lib/return-to";

type AuthStatus = "signed-out" | "loading" | "signed-in";
type AuthContextValue = {
  status: AuthStatus;
  sessionExpired: boolean;
  faculty: boolean;
  displayName?: string;
  profile: MeProfile | null;
  signIn: (username: string, password: string, returnTo?: string | null) => Promise<void>;
  signOut: () => Promise<void>;
  clearSessionExpired: () => void;
};

const AuthContext = createContext<AuthContextValue | null>(null);
const ThemeContext = createContext<PublicTenantBranding | null>(null);

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used within AppProviders");
  return value;
}

export function useTheme() {
  return useContext(ThemeContext);
}

async function loadAccount(role: string | undefined, slug: string) {
  if (role === "faculty") {
    const [theme, staff] = await Promise.all([getPublicBranding(slug), facultyProfile()]);
    return { theme, profile: null, staff };
  }
  const [theme, profile] = await Promise.all([getTheme(), getProfile()]);
  return { theme, profile, staff: null };
}

function destination(candidate: string | null | undefined, faculty: boolean) {
  const safe = sanitizeReturnTo(candidate, window.location.origin);
  if (faculty) return safe.startsWith("/faculty/") ? safe : "/faculty/dashboard";
  return safe.startsWith("/faculty/") ? "/dashboard" : safe;
}

export function AppProviders({ children }: { children: ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const slug = getTenantSlug();
  const [status, setStatus] = useState<AuthStatus>("loading");
  const [sessionExpired, setSessionExpired] = useState(false);
  const [signedOutNotice, setSignedOutNotice] = useState(false);
  const [staff, setStaff] = useState<Awaited<ReturnType<typeof facultyProfile>> | null>(null);
  const faculty = !!staff;
  const [profile, setProfile] = useState<MeProfile | null>(null);
  const [theme, setTheme] = useState<PublicTenantBranding>({
    name: "Student Portal",
    logo_url: null,
    primary_color: "#2563EB",
    login_background_url: null,
  });

  useEffect(() => {
    const { brand, hover, onBrand } = buildBrandColors(theme.primary_color);
    const { style } = document.documentElement;
    style.setProperty("--brand", brand);
    style.setProperty("--brand-hover", hover);
    style.setProperty("--on-brand", onBrand);
  }, [theme.primary_color]);

  useEffect(() => {
    function onSessionExpired() {
      setSessionExpired(true);
      setStatus("signed-out");
      router.replace("/login");
    }
    window.addEventListener("session-expired", onSessionExpired);
    return () => window.removeEventListener("session-expired", onSessionExpired);
  }, [router]);

  useEffect(() => {
    let active = true;
    let authenticated = false;
    getPublicBranding(slug).then((branding) => {
      if (active && !authenticated) setTheme(branding);
    }).catch(() => undefined);
    silentRefresh()
      .then(() => {
        const identity = getRefreshedIdentity();
        return loadAccount(identity.role, identity.tenant_slug ?? slug);
      })
      .then(({theme: signedInTheme, profile: currentProfile, staff}) => {
        if (!active) return;
        authenticated = true;
        setStaff(staff);
        setTheme(signedInTheme);
        setProfile(currentProfile);
        setStatus("signed-in");
      })
      .catch(() => {
        if (!active) return;
        setStatus("signed-out");
      });
    return () => { active = false; };
  }, [slug]);

  useEffect(() => {
    if (status === "loading") return;
    if (process.env.NODE_ENV === "development" && pathname === "/design") return;
    if (status === "signed-out" && pathname !== "/login") {
      const returnTo = `${pathname}${window.location.search}`;
      router.replace(`/login?returnTo=${encodeURIComponent(returnTo)}`);
    }
    if (status === "signed-in" && pathname === "/login") {
      const returnTo = new URLSearchParams(window.location.search).get("returnTo");
      router.replace(destination(returnTo, faculty));
    } else if (status === "signed-in" && faculty !== pathname.startsWith("/faculty/")) {
      router.replace(faculty ? "/faculty/dashboard" : "/dashboard");
    }
  }, [pathname, router, status, faculty]);

  const signIn = useCallback(async (username: string, password: string, returnTo?: string | null) => {
    setSignedOutNotice(false);
    setStatus("loading");
    const identity = await login(slug, username, password);
    const {theme: signedInTheme, profile: currentProfile, staff} = await loadAccount(identity.role, slug);
    setStaff(staff);
    setTheme(signedInTheme);
    setProfile(currentProfile);
    setSessionExpired(false);
    setStatus("signed-in");
    router.replace(destination(returnTo, !!staff));
  }, [router, slug]);

  const signOut = useCallback(async () => {
    await logout();
    setSignedOutNotice(true);
    setStatus("signed-out");
    setProfile(null);
    setStaff(null);
    setSessionExpired(false);
    router.replace("/login");
  }, [router]);

  return (
    <AuthContext.Provider value={{ status, sessionExpired, profile, faculty, displayName: staff?.full_name ?? profile?.full_name, signIn, signOut, clearSessionExpired: () => setSessionExpired(false) }}>
      <ThemeContext.Provider value={theme}>
        {status === "signed-in" && pathname !== "/login" && faculty !== pathname.startsWith("/faculty/") ? null : children}
        <div role="status" className={signedOutNotice ? "portal-toast" : "sr-only"}>
          {signedOutNotice && <>Signed out <button type="button" onClick={() => setSignedOutNotice(false)} aria-label="Dismiss sign-out message">×</button></>}
        </div>
      </ThemeContext.Provider>
    </AuthContext.Provider>
  );
}
