"use client";

import { useState } from "react";
import ResumeResult from "@/components/resume/ResumeResult";
import ResumeUpload from "@/components/resume/ResumeUpload";
import { AiLoader, ErrorBanner, PageHeader } from "@/components/ui";
import { api } from "@/lib/api";

// Failures that a retry with the same file could fix.
const RETRYABLE = ["network", "model_busy", "review_invalid", "internal_error"];

export default function Resume() {
  const [file, setFile] = useState(null);
  const [review, setReview] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  async function submit(next) {
    setFile(next);
    setBusy(true);
    setError(null);
    try {
      setReview(await api.reviewResume(next));
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-[720px]">
      <PageHeader title="Resume reviewer" subtitle="Get an ATS score and fixes for your resume">
        {review && <button type="button" className="btn-ghost" onClick={() => setReview(null)}>Review another</button>}
      </PageHeader>
      {busy && <AiLoader messages={["Reading your resume…", "Checking ATS readability…", "Writing suggestions…"]} />}
      {!busy && !review && (
        <div className="flex flex-col gap-3">
          <ErrorBanner error={error} onRetry={RETRYABLE.includes(error?.code) ? () => submit(file) : undefined} />
          <ResumeUpload onSubmit={submit} />
        </div>
      )}
      {!busy && review && <ResumeResult review={review} />}
    </div>
  );
}
