const paths = {
  courses: "M3 5h6c2 0 3 1 3 3v12c0-2-1-3-3-3H3z M21 5h-6c-2 0-3 1-3 3v12c0-2 1-3 3-3h6z",
  attendance: "M4 12l4 4L20 4 M4 21h16",
  profile: "M16 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0z M4 21v-2a5 5 0 0 1 5-5h6a5 5 0 0 1 5 5v2",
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
