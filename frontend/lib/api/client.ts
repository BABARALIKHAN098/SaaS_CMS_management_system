import type {
  ApiError,
  AssignmentItem,
  AssignmentList,
  AttendanceRecordPage,
  AttendanceSummaryPage,
  Dashboard,
  EnrollmentDetail,
  EnrollmentPage,
  MeProfile,
  PublicTenantBranding,
  PublicTheme,
  SubmissionReceipt,
} from "../api/generated";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

let accessToken: string | null = null;
let refreshedIdentity: { role?: string; tenant_slug?: string } = {};
export function getRefreshedIdentity() { return refreshedIdentity; }

let refreshInFlight: Promise<string> | null = null;

export function setAccessToken(token: string | null) {
  accessToken = token;
}

export function getAccessToken() {
  return accessToken;
}

export class ApiClientError extends Error {
  code: string;
  requestId: string;

  constructor(error: ApiError) {
    super(error.message);
    this.code = error.code;
    this.requestId = error.request_id;
  }
}

async function authenticatedFetch(path: string, init: RequestInit = {}, contentType?: string) {
  const makeRequest = () => {
    const requestHeaders = new Headers(init.headers);
    if (accessToken) requestHeaders.set("Authorization", `Bearer ${accessToken}`);
    if (contentType) requestHeaders.set("Content-Type", contentType);
    return fetch(`${API_URL}${path}`, { ...init, headers: requestHeaders });
  };
  let response = await makeRequest();
  if (response.status === 401) {
    try {
      await silentRefresh();
      response = await makeRequest();
    } catch {
      setAccessToken(null);
      if (typeof window !== "undefined") {
        window.dispatchEvent(new CustomEvent("session-expired"));
      }
    }
  }
  return response;
}

async function parseResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let error: ApiError;
    try {
      error = await response.json() as ApiError;
    } catch {
      error = { code: "request_failed", message: "Request failed", request_id: "unknown" };
    }
    throw new ApiClientError(error);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

async function backendRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  return parseResponse<T>(await authenticatedFetch(path, init, "application/json"));
}

export async function getPublicBranding(slug: string) {
  return backendRequest<PublicTenantBranding>(
    `/api/v1/public/tenants/${encodeURIComponent(slug)}/branding`
  );
}

export async function getTheme() {
  return backendRequest<PublicTheme>("/api/v1/me/theme");
}

export async function getDashboard() {
  return backendRequest<Dashboard>("/api/v1/me/dashboard");
}

export async function getProfile() {
  return backendRequest<MeProfile>("/api/v1/me");
}

export async function getEnrollments(params: {
  status: "enrolled" | "completed" | "dropped";
  page: number;
  pageSize: number;
}) {
  const query = new URLSearchParams({
    status: params.status,
    page: String(params.page),
    page_size: String(params.pageSize),
  });
  return backendRequest<EnrollmentPage>(`/api/v1/me/enrollments?${query}`);
}

export async function getEnrollment(id: string) {
  return backendRequest<EnrollmentDetail>(`/api/v1/me/enrollments/${encodeURIComponent(id)}`);
}

export async function getAttendance(params: { page: number; pageSize: number }) {
  const query = new URLSearchParams({
    page: String(params.page),
    page_size: String(params.pageSize),
  });
  return backendRequest<AttendanceSummaryPage>(`/api/v1/me/attendance?${query}`);
}

export async function getAttendanceRecords(
  enrollmentId: string,
  params: { page: number; pageSize: number; fromDate: string; toDate: string }
) {
  const query = new URLSearchParams({
    page: String(params.page),
    page_size: String(params.pageSize),
  });
  if (params.fromDate) query.set("from_date", params.fromDate);
  if (params.toDate) query.set("to_date", params.toDate);
  return backendRequest<AttendanceRecordPage>(
    `/api/v1/me/attendance/${encodeURIComponent(enrollmentId)}?${query}`
  );
}

export type WeekTimetableItem = {
  course_code: string;
  course_title: string;
  instructor_name: string;
  weekday: number;
  start_time: string;
  end_time: string;
  room: string | null;
  course_offering_id: string;
};

export type TimetableDayItem = WeekTimetableItem & {
  type: "regular" | "makeup";
  status: "scheduled" | "held" | "cancelled" | null;
};

export type MakeupClassItem = {
  course_code: string;
  course_title: string;
  instructor_name: string;
  class_date: string;
  start_time: string;
  end_time: string;
  room: string | null;
  reason: string | null;
};

export type ExamItem = {
  course_code: string;
  course_title: string;
  exam_type: "mid_term" | "final_term";
  exam_date: string;
  start_time: string;
  end_time: string;
  room: string | null;
};

export type WeekTimetableResponse = { timezone: string; items: WeekTimetableItem[] };
export type DayTimetableResponse = { timezone: string; date: string; items: TimetableDayItem[] };
export type MakeupClassPage = { timezone: string; items: MakeupClassItem[]; page: number; page_size: number; total: number };
export type ExamPage = { timezone: string; items: ExamItem[] };

export function getTimetableWeek() {
  return backendRequest<WeekTimetableResponse>("/api/v1/me/timetable/week");
}

export function getTimetableDay(date?: string) {
  const query = date ? `?date=${encodeURIComponent(date)}` : "";
  return backendRequest<DayTimetableResponse>(`/api/v1/me/timetable/day${query}`);
}

export function getMakeupClasses(params: { page: number; pageSize: number }) {
  const query = new URLSearchParams({
    page: String(params.page),
    page_size: String(params.pageSize),
  });
  return backendRequest<MakeupClassPage>(`/api/v1/me/timetable/makeup?${query}`);
}

export function getExams(examType?: "mid_term" | "final_term") {
  const query = examType ? `?exam_type=${encodeURIComponent(examType)}` : "";
  return backendRequest<ExamPage>(`/api/v1/me/exams${query}`);
}

export type AssignmentStatus = AssignmentItem["status"];
export type AssignmentPage = AssignmentList;

export async function getAssignments(params: {
  status?: AssignmentStatus | "";
  course?: string;
  page: number;
  pageSize: number;
}) {
  const query = new URLSearchParams({
    page: String(params.page),
    page_size: String(params.pageSize),
  });
  if (params.status) query.set("status", params.status);
  if (params.course) query.set("course", params.course);
  return backendRequest<AssignmentPage>(`/api/v1/me/assignments?${query}`);
}

export function getAssignment(id: string) {
  return backendRequest<AssignmentItem>(
    `/api/v1/me/assignments/${encodeURIComponent(id)}`
  );
}

export async function uploadAssignmentSubmission(id: string, file: File) {
  const form = new FormData();
  form.append("file", file);
  const response = await authenticatedFetch(
    `/api/v1/me/assignments/${encodeURIComponent(id)}/submission`,
    { method: "POST", body: form }
  );
  return parseResponse<SubmissionReceipt>(response);
}

export async function deleteAssignmentSubmission(id: string) {
  const response = await authenticatedFetch(
    `/api/v1/me/assignments/${encodeURIComponent(id)}/submission`,
    { method: "DELETE" }
  );
  if (!response.ok) return parseResponse<void>(response);
}

async function downloadProtectedFile(path: string, filename: string) {
  const response = await authenticatedFetch(path);
  if (!response.ok) return parseResponse<void>(response);
  const blob = await response.blob();
  const objectUrl = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = objectUrl;
  if (path.startsWith("/api/v1/faculty/")) {
    link.target = "_blank";
    link.rel = "noopener";
  }
  link.download = filename;
  link.click();
  URL.revokeObjectURL(objectUrl);
}

export function downloadAssignmentBrief(id: string) {
  return downloadProtectedFile("/api/v1/me/assignments/" + encodeURIComponent(id) + "/brief", "assignment-brief.pdf");
}

export function downloadCourseMaterial(enrollmentId: string, itemId: string, filename: string) {
  const path = "/api/v1/me/enrollments/" + encodeURIComponent(enrollmentId)
    + "/contents/" + encodeURIComponent(itemId) + "/file";
  return downloadProtectedFile(path, filename);
}

export function getCourseSyllabus(enrollmentId: string) {
  return backendRequest<import("./schema").components["schemas"]["SyllabusResponse"]>(
    "/api/v1/me/enrollments/" + encodeURIComponent(enrollmentId) + "/syllabus",
  );
}

export function getCourseContents(enrollmentId: string) {
  return backendRequest<import("./schema").components["schemas"]["MaterialList"]>(
    "/api/v1/me/enrollments/" + encodeURIComponent(enrollmentId) + "/contents",
  );
}

export function getOnlineClasses(enrollmentId: string) {
  return backendRequest<import("./schema").components["schemas"]["SessionList"]>(
    "/api/v1/me/enrollments/" + encodeURIComponent(enrollmentId) + "/online-classes",
  );
}
export async function login(
  tenantSlug: string,
  username: string,
  password: string
) {
  const response = await fetch("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ tenant_slug: tenantSlug, username, password }),
  });
  if (!response.ok) {
    const error = await response.json() as ApiError;
    throw new ApiClientError(error);
  }
  const data = await response.json() as { access_token: string; profile: { role: string; full_name: string; registration_number: string | null; tenant_name: string } };
  setAccessToken(data.access_token);
  return data.profile;
}

export async function silentRefresh() {
  if (!refreshInFlight) {
    refreshInFlight = (async () => {
      const response = await fetch("/api/auth/refresh", { method: "POST" });
      if (!response.ok) throw new Error("refresh_failed");
      const data = await response.json() as { access_token: string; role?: string; tenant_slug?: string };
      refreshedIdentity = { role: data.role, tenant_slug: data.tenant_slug };
      setAccessToken(data.access_token);
      return data.access_token;
    })();
  }
  try {
    return await refreshInFlight;
  } finally {
    refreshInFlight = null;
  }
}

export async function logout() {
  await fetch("/api/auth/logout", { method: "POST" });
  setAccessToken(null);
}

export function getGrades() {
  return backendRequest<import("./schema").components["schemas"]["GradeList"]>("/api/v1/me/grades");
}

export function getGrade(enrollmentId: string) {
  return backendRequest<import("./schema").components["schemas"]["GradeDetail"]>(
    "/api/v1/me/grades/" + encodeURIComponent(enrollmentId),
  );
}

export function getResults() {
  return backendRequest<import("./schema").components["schemas"]["Results"]>("/api/v1/me/results");
}

export function getFeeSummary() {
  return backendRequest<import("./schema").components["schemas"]["FeeSummary"]>("/api/v1/me/fees/summary");
}

export function getFeeLedger(params: { start: string; end: string; page: number; pageSize: number }) {
  const query = new URLSearchParams({ page: String(params.page), page_size: String(params.pageSize) });
  if (params.start) query.set("start", params.start);
  if (params.end) query.set("end", params.end);
  return backendRequest<import("./schema").components["schemas"]["LedgerPage"]>(
    "/api/v1/me/fees/ledger?" + query,
  );
}

export function getEvents(period: "upcoming" | "past" = "upcoming") {
  return backendRequest<import("./schema").components["schemas"]["EventList"]>("/api/v1/me/events?period=" + period);
}

export function getCampusEvent(id: string) {
  return backendRequest<import("./schema").components["schemas"]["EventItem"]>("/api/v1/me/events/" + encodeURIComponent(id));
}

export function getAnnouncements() {
  return backendRequest<import("./schema").components["schemas"]["AnnouncementList"]>("/api/v1/me/announcements");
}

export function getNotifications() {
  return backendRequest<import("./schema").components["schemas"]["NotificationList"]>("/api/v1/me/notifications");
}

export function markNotificationRead(id: string) {
  return backendRequest<import("./schema").components["schemas"]["NotificationItem"]>(
    "/api/v1/me/notifications/" + encodeURIComponent(id) + "/read",
    { method: "POST" },
  );
}

type ServicesSchemas = import("./schema").components["schemas"];

export function getEnabledModules() {
  return backendRequest<ServicesSchemas["EnabledModules"]>("/api/v1/me/modules");
}

export function getHelpTickets(page: number) {
  return backendRequest<ServicesSchemas["TicketList"]>("/api/v1/me/help-desk/tickets?page=" + page);
}

export function createHelpTicket(payload: ServicesSchemas["TicketInput"]) {
  return backendRequest<ServicesSchemas["TicketItem"]>("/api/v1/me/help-desk/tickets", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getHelpTicket(id: string) {
  return backendRequest<ServicesSchemas["TicketDetail"]>(
    "/api/v1/me/help-desk/tickets/" + encodeURIComponent(id),
  );
}

export function replyToHelpTicket(id: string, body: string) {
  return backendRequest<ServicesSchemas["ReplyItem"]>(
    "/api/v1/me/help-desk/tickets/" + encodeURIComponent(id) + "/messages",
    { method: "POST", body: JSON.stringify({ body }) },
  );
}

export function searchLibrary(query: string, page: number) {
  const params = new URLSearchParams({ q: query, page: String(page) });
  return backendRequest<ServicesSchemas["BookList"]>("/api/v1/me/library/search?" + params);
}

export function getOfficeContacts() {
  return backendRequest<ServicesSchemas["OfficeList"]>("/api/v1/me/contacts");
}

export function getAcademicCalendar(filters: { start: string; end: string; page: number }) {
  const params = new URLSearchParams({ page: String(filters.page) });
  if (filters.start) params.set("start", filters.start);
  if (filters.end) params.set("end", filters.end);
  return backendRequest<import("./schema").components["schemas"]["CalendarPage"]>("/api/v1/me/calendar?" + params);
}

export function getStudentPreferences() {
  return backendRequest<import("./schema").components["schemas"]["Preferences"]>("/api/v1/me/preferences");
}

export function saveStudentTheme(color_mode: "light" | "dark") {
  return backendRequest<import("./schema").components["schemas"]["Preferences"]>("/api/v1/me/preferences", {
    method: "PUT",
    body: JSON.stringify({ color_mode }),
  });
}

type FacultyTypes = import("./schema").components["schemas"];
export const facultyProfile = () => backendRequest<FacultyTypes["FacultyProfileResponse"]>("/api/v1/faculty/me");
export const facultyDashboard = () => backendRequest<FacultyTypes["FacultyDashboard"]>("/api/v1/faculty/dashboard");
export const facultyCourses = () => backendRequest<FacultyTypes["Offering"][]>("/api/v1/faculty/courses");
export const facultyCourse = (id: string) => backendRequest<FacultyTypes["Detail"]>("/api/v1/faculty/courses/" + encodeURIComponent(id));
export const facultyStudents = (id: string, page: number) => backendRequest<FacultyTypes["Roster"]>(
  "/api/v1/faculty/courses/" + encodeURIComponent(id) + "/students?page=" + page
);

const attendanceBase = "/api/v1/faculty/attendance";
export type Meeting = FacultyTypes["ClassItem"];
export type RollCall = FacultyTypes["RollCall"];
export type Mark = FacultyTypes["Mark"];
export function attendanceClasses(day: string) {
  return backendRequest<FacultyTypes["Classes"]>(attendanceBase + "/classes" +
    (day ? "?date=" + encodeURIComponent(day) : ""));
}
export function attendanceRoster(key: string) {
  return backendRequest<RollCall>(attendanceBase + "/sessions/" + encodeURIComponent(key));
}
export function saveAttendance(key: string, version: number, records: Mark[]) {
  return backendRequest<RollCall>(attendanceBase + "/sessions/" + encodeURIComponent(key), {
    method: "PUT", body: JSON.stringify({version, records}),
  });
}
export function courseAttendance(id: string, page: number, riskOnly: boolean, order: "asc" | "desc") {
  const query = new URLSearchParams({page: String(page), at_risk_only: String(riskOnly), order});
  return backendRequest<FacultyTypes["CourseAttendance"]>(
    "/api/v1/faculty/courses/" + encodeURIComponent(id) + "/attendance/summary?" + query
  );
}


export function coursework<T>(path: string, method = "GET", data?: unknown) {
  return backendRequest<T>("/api/v1/faculty/" + path, {method, body: JSON.stringify(data)});
}

export async function putBrief(id: string, file: File) {
  const form = new FormData();
  form.append("file", file);
  return parseResponse(await authenticatedFetch("/api/v1/faculty/assignments/" + id + "/brief", { method:"PUT", body:form }));
}

export function facultyPdf(path: string) {
  return downloadProtectedFile("/api/v1/faculty/" + path, path.endsWith("brief") ? "brief.pdf" : "submission.pdf");
}
