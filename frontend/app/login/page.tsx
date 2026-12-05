"use client";

import { useState, type CSSProperties, type FormEvent } from "react";
import { useAuth, useTheme } from "../../components/providers";

export default function LoginPage() {
  const auth = useAuth();
  const theme = useTheme();
  const [username, setUsername] = useState(() =>
    typeof window === "undefined" ? "" : window.localStorage.getItem("remembered_username") ?? ""
  );
  const [password, setPassword] = useState("");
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
    "--theme": theme?.primary_color ?? "#2563EB",
    "--sign-in-text": theme?.primary_color?.toUpperCase() === "#16A34A" ? "#052E16" : "#FFFFFF",
    backgroundImage: theme?.login_background_url
      ? `linear-gradient(rgba(15,23,42,.72), rgba(15,23,42,.72)), url("${theme.login_background_url}")`
      : undefined,
  } as CSSProperties;

  return (
    <main className="login-page" style={style}>
      <section className="login-panel" aria-labelledby="login-title">
        <div className="login-brand">
          <span className="brand-mark" aria-hidden="true">{theme?.name?.charAt(0) ?? "S"}</span>
          <div><p>Welcome to</p><h1 id="login-title">{theme?.name ?? "Student Portal"}</h1></div>
        </div>
        <form onSubmit={submit} noValidate>
          <label htmlFor="username">Username</label>
          <input id="username" name="username" autoComplete="username" value={username} onChange={(event) => setUsername(event.target.value)} />
          <label htmlFor="password">Password</label>
          <input id="password" name="password" type="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} />
          <label className="remember"><input type="checkbox" checked={rememberUsername} onChange={(event) => setRememberUsername(event.target.checked)} /> Remember username</label>
          {error && <p className="form-error" role="alert">{error}</p>}
          {auth.sessionExpired && <p className="form-error" role="status">Your session expired. Sign in again.</p>}
          <button className="sign-in" type="submit" disabled={submitting}>{submitting ? "Signing in..." : "Sign in"}</button>
        </form>
        <footer>Student Portal · support@example.invalid</footer>
      </section>
    </main>
  );
}
