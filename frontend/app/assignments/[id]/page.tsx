"use client";

import { useParams } from "next/navigation";
import { useCallback } from "react";
import { AssignmentDetailContent } from "../../../components/assignments-content";
import { BackLink, ErrorState, LoadingState, NotFoundState, SessionExpiredState, usePageTitle } from "../../../components/page-states";
import { PageShell } from "../../../components/page-shell";
import { useAuth } from "../../../components/providers";
import { useResource } from "../../../components/use-resource";
import { getAssignment } from "../../../lib/api/client";

export default function AssignmentDetailPage() {
  const { id } = useParams<{ id: string }>();
  usePageTitle("Assignment details");
  const auth = useAuth();
  const load = useCallback(() => getAssignment(id), [id]);
  const resource = useResource(load, undefined, true, auth.status === "signed-in");

  if (auth.sessionExpired || resource.status === "expired") {
    return <PageShell><SessionExpiredState /></PageShell>;
  }
  return (
    <PageShell>
      <BackLink href="/assignments">Back to assignments</BackLink>
      {resource.status === "loading" && <LoadingState />}
      {resource.status === "error" && <ErrorState onRetry={resource.retry} />}
      {resource.status === "not-found" && <NotFoundState />}
      {resource.status === "success" && resource.data && (
        <AssignmentDetailContent item={resource.data} onRefresh={resource.retry} />
      )}
    </PageShell>
  );
}
