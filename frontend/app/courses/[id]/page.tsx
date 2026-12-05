"use client";

import { useCallback } from "react";
import { useParams } from "next/navigation";
import { BackLink, ErrorState, LoadingState, NotFoundState, SessionExpiredState, usePageTitle } from "../../../components/page-states";
import { CourseDetailContent } from "../../../components/student-content";
import { PageShell } from "../../../components/page-shell";
import { useAuth } from "../../../components/providers";
import { useResource } from "../../../components/use-resource";
import { getEnrollment } from "../../../lib/api/client";

export default function CourseDetailPage() {
  const params = useParams<{ id: string }>();
  const id = params.id;
  const auth = useAuth();
  const load = useCallback(() => getEnrollment(id), [id]);
  const resource = useResource(load, undefined, true, auth.status === "signed-in");
  usePageTitle(resource.data?.course_title ?? "Course details");

  if (auth.sessionExpired || resource.status === "expired") return <PageShell><SessionExpiredState /></PageShell>;
  return (
    <PageShell>
      <BackLink href="/courses">Back to courses</BackLink>
      {resource.status === "loading" && <LoadingState />}
      {resource.status === "error" && <ErrorState onRetry={resource.retry} />}
      {resource.status === "not-found" && <NotFoundState />}
      {resource.status === "success" && resource.data && <CourseDetailContent item={resource.data} />}
    </PageShell>
  );
}
