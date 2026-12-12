"use client";

import { useState, type CSSProperties, type FormEvent } from "react";
import { PortalIcon } from "../../components/portal-icon";
import { TenantMark } from "../../components/tenant-mark";
import { useAuth, useTheme } from "../../components/providers";

export default function LoginPage() {
  const auth = useAuth();
  const theme = useTheme();
  const [username, setUsername] = useState(() =>
    typeof window === "undefined" ? "" : window.localStorage.getItem("remembered_username") ?? ""
  );
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [rememberUsername, setRememberUsername] = useState(Boolean(username));
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);


  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    if (!username.trim() || !password) {
      setError("Enter your username and password.");
      return;
    }
    setSubmitting(true);
    try {
      const returnTo = new URLSearchParams(window.location.search).get("returnTo");
      await auth.signIn(username, password, returnTo);
      if (rememberUsername) localStorage.setItem("remembered_username", username);
      else localStorage.removeItem("remembered_username");
    } catch (cause) {
      const code = cause instanceof Error && "code" in cause ? String((cause as Error & { code: string }).code) : "";
      setError(code === "rate_limited" ? "Too many sign-in attempts. Please try again later." : "We could not sign you in. Check your details and try again.");
    } finally {
      setSubmitting(false);
    }
  }

  const tenantName = theme?.name ?? "Student Portal";
  const style = {
    backgroundImage: theme?.login_background_url
      ? `url(${JSON.stringify(theme.login_background_url)})`
      : undefined,
  } as CSSProperties;

  return (
    <main className="login-page" style={style}>
      <section className="login-panel" aria-labelledby="login-title">
        <div className="login-brand">
          <TenantMark name={tenantName} logo={theme?.logo_url} />
          <span>{tenantName}</span>
        </div>
        <header className="login-heading">
          <span className="login-symbol"><PortalIcon name="lock" /></span>
          <h1 id="login-title">Student Portal</h1>
        </header>
        <form onSubmit={submit} noValidate>
          <label className="sr-only" htmlFor="username">Username</label>
          <div className="login-input">
            <PortalIcon name="profile" />
            <input id="username" placeholder="Username" name="username" autoComplete="username" value={username} onChange={(event) => setUsername(event.target.value)} />
          </div>
          <label className="sr-only" htmlFor="password">Password</label>
          <div className="login-input">
            <PortalIcon name="lock" />
            <input id="password" placeholder="Password" name="password" type={showPassword ? "text" : "password"} autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} />
            <button type="button" className="login-password-toggle" aria-controls="password" aria-label={showPassword ? "Hide characters" : "Show characters"} onClick={() => setShowPassword((visible) => !visible)}>{showPassword ? "Hide" : "Show"}</button>
          </div>
          <label className="remember"><input type="checkbox" checked={rememberUsername} onChange={(event) => setRememberUsername(event.target.checked)} /> Remember username</label>
          {error && <p className="form-error" role="alert"><span aria-hidden="true">⚠ </span>{error}</p>}
          {auth.sessionExpired && <p className="form-error" role="status">Your session expired. Sign in again.</p>}
          <button className="sign-in" type="submit" disabled={submitting} aria-busy={submitting}><span className="button-spinner" aria-hidden="true" />{submitting ? "Signing in..." : "Sign in"}</button>
        </form>
        <footer className="login-footer">
          Powered by {tenantName}<br />
          &copy; {new Date().getFullYear()} {tenantName}. All rights reserved.
        </footer>
      </section>
    </main>
  );
}
