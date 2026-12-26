import { PageShell } from "../../components/page-shell";
import "./faculty.css";

export const metadata = { title: "Faculty Portal" };

export default function FacultyLayout({ children }: { children: React.ReactNode }) {
  return <PageShell><div className="faculty">{children}</div></PageShell>;
}
