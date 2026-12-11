import Link from "next/link";
import { PortalIcon } from "../components/portal-icon";

export default function NotFoundPage() {
  return (
    <main className="page-content">
      <section className="panel not-found empty-state">
        <PortalIcon name="empty" className="empty-state-mark" />
        <h1>We could not find that page</h1>
        <p>Check the address or return to your student dashboard.</p>
        <Link href="/dashboard">Back to dashboard</Link>
      </section>
    </main>
  );
}
