"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback } from "react";
import ReportView from "@/components/ReportView";
import { AiLoader, ErrorBanner, PageHeader, Stages } from "@/components/ui";
import { api, useLoad } from "@/lib/api";

export default function ReportPage() {
  const { id } = useParams();
  const { data, error, loading, reload } = useLoad(useCallback(() => api.report(id), [id]));

  let action = null;
  if (error?.code === "session_not_found") action = <Link href="/interview/new" className="btn-ghost">New interview</Link>;
  if (error?.code === "interview_not_finished") action = <Link href={`/interview/${id}`} className="btn-ghost">Continue interview</Link>;

  return (
    <div className="mx-auto max-w-[720px]">
      <Stages current="Report" />
      <PageHeader title="Interview report" />
      {loading && <AiLoader messages={["Preparing your report…", "Reading your answers…", "Scoring each response…"]} />}
      <ErrorBanner error={error} onRetry={action ? undefined : reload} action={action} />
      {data && (
        <>
          <ReportView report={data} />
          <div className="mt-4 flex flex-col gap-3 sm:flex-row">
            <Link href="/interview/new" className="btn-primary flex-1">Start new interview</Link>
            <Link href={`/sessions/${id}`} className="btn-ghost flex-1">Review answers</Link>
          </div>
        </>
      )}
    </div>
  );
}
