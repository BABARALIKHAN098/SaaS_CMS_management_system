const paths = {
  home: "M3 11l9-8 9 8M5 10v11h5v-7h4v7h5V10",
  search: "M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0 M15 15l6 6",
  help: "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0 M9 9a3 3 0 1 1 4 3q-1 .5-1 2m0 3v.1",
  phone: "M5 3h4l1 5-3 2q2 5 7 7l2-3 5 1v4q0 2-3 2C10 21 3 14 3 6q0-3 2-3z",
  gpa: "M2 9l10-5 10 5-10 5z M6 11v6q6 5 12 0v-6 M22 9v7",
  wallet: "M20 7H5a2 2 0 0 1 0-4h13v4 M3 5v14q0 2 2 2h15V7 M21 12h-6v4h6z",
  alert: "M12 3 2 21h20z M12 10v4m0 3v.1",
  clock: "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0 M12 7v5l4 2",
  courses: "M3 5h6c2 0 3 1 3 3v12c0-2-1-3-3-3H3z M21 5h-6c-2 0-3 1-3 3v12c0-2 1-3 3-3h6z",
  attendance: "M4 12l4 4L20 4 M4 21h16",
  profile: "M16 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0z M4 21v-2a5 5 0 0 1 5-5h6a5 5 0 0 1 5 5v2",
  lock: "M7 10V7a5 5 0 0 1 10 0v3 M6 10h12a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2z M12 14v3",
  timetable: "M4 5h16v15H4z M4 10h16 M8 3v4 M16 3v4 M8 14h1 M12 14h1 M16 14h1",
  exams: "M6 3h8l4 4v14H6z M14 3v5h4 M9 12h6 M9 16h6",
  assignments: "M8 5H5v16h14V5h-3 M8 3h8v4H8z M8 12h8 M8 16h5",
  notices: "M5 17h14l-2-4V9a5 5 0 0 0-10 0v4z M10 21h4",
  empty: "M4 13h5l2 3h2l2-3h5 M4 13l3-7h10l3 7v7H4z",
};

export type PortalIconName = keyof typeof paths;

export function PortalIcon({ name, className }: { name: PortalIconName; className?: string }) {
  return <svg className={className} width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={paths[name]} /></svg>;
}
