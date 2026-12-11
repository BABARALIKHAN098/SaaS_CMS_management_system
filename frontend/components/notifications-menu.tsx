"use client";

import Link from "next/link";
import { useRef, useState } from "react";
import { getNotifications, markNotificationRead } from "../lib/api/client";
import { useAuth } from "./providers";
import { useResource } from "./use-resource";

export function NotificationsMenu() {
  const auth = useAuth();
  const inbox = useResource(getNotifications, undefined, false, auth.status === "signed-in");
  const dialog = useRef<HTMLDialogElement>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const unread = inbox.data?.unread_count;

  async function markRead(id: string) {
    setBusy(true);
    setMessage("");
    try {
      await markNotificationRead(id);
      inbox.retry();
    } catch {
      setMessage("Could not mark the notification as read.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <button type="button" className="notifications-toggle" aria-haspopup="dialog"
        onClick={() => dialog.current?.showModal()}>
        Notices{unread === undefined ? "" : " (" + unread + " unread)"}
      </button>
      <dialog className="account-dialog" ref={dialog} aria-label="Notifications">
        <h2>Notifications</h2>
        {inbox.status === "loading" && <p role="status">Loading notifications…</p>}
        {inbox.status === "error" && <button type="button" onClick={inbox.retry}>Retry notifications</button>}
        {inbox.status === "expired" && <p>Your session expired.</p>}
        {inbox.status === "success" && (
          inbox.data?.items.length ? (
            <ul>{inbox.data.items.map((item) => (
              <li key={item.id}>
                <strong>{item.title}</strong>
                <p>{item.message}</p>
                {item.link && /^\/(?:events|announcements|grades|fees)(?:\/[a-f0-9-]+)?$/.test(item.link) && (
                  <Link href={item.link} onClick={() => dialog.current?.close()}>Open details for {item.title}</Link>
                )}
                {item.read_at ? <p>Read</p> : (
                  <button type="button" disabled={busy} onClick={() => void markRead(item.id)}>Mark {item.title} as read</button>
                )}
              </li>
            ))}</ul>
          ) : <p>No notifications yet.</p>
        )}
        {message && <p role="alert">{message}</p>}
        <button type="button" onClick={() => dialog.current?.close()}>Close notifications</button>
      </dialog>
    </>
  );
}
