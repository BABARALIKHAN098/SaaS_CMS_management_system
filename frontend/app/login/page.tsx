"use client";

import { useState, type CSSProperties, type FormEvent } from "react";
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
  const [rememberUsername, setRememberUsername] = useState(false);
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

  const style = {
    backgroundImage: theme?.login_background_url
      ? `linear-gradient(var(--login-scrim), var(--login-scrim)), url("${theme.login_background_url}")`
      : undefined,
  } as CSSProperties;

  return (
    <main className="login-page" style={style}>
      <section className="login-panel" aria-labelledby="login-title">
        <div className="login-brand">
          <TenantMark name={theme?.name ?? "Student Portal"} logo={theme?.logo_url} />
          <div><p>Welcome to</p><h1 id="login-title">{theme?.name ?? "Student Portal"}</h1></div>
        </div>
        <form onSubmit={submit} noValidate>
          <label htmlFor="username">Username</label>
          <input id="username" name="username" autoComplete="username" value={username} onChange={(event) => setUsername(event.target.value)} />
          <label htmlFor="password">Password</label>
          <div className="password-field">
            <input id="password" name="password" type={showPassword ? "text" : "password"} autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} />
            <button type="button" className="button button-secondary" aria-controls="password" aria-label={showPassword ? "Hide characters" : "Show characters"} onClick={() => setShowPassword((visible) => !visible)}>{showPassword ? "Hide" : "Show"}</button>
          </div>
          <label className="remember"><input type="checkbox" checked={rememberUsername} onChange={(event) => setRememberUsername(event.target.checked)} /> Remember username</label>
          {error && <p className="form-error" role="alert"><span aria-hidden="true">⚠ </span>{error}</p>}
          {auth.sessionExpired && <p className="form-error" role="status">Your session expired. Sign in again.</p>}
          <button className="sign-in" type="submit" disabled={submitting} aria-busy={submitting}><span className="button-spinner" aria-hidden="true" />{submitting ? "Signing in..." : "Sign in"}</button>
        </form>
        <footer>Student Portal · support@example.invalid</footer>
      </section>
    </main>
  );
}
