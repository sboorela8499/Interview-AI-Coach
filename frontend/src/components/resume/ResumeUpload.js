"use client";

import { useState } from "react";
import { Icon } from "@/components/ui";

const TYPES = [".pdf", ".docx", ".txt"];
const MAX_BYTES = 2 * 1024 * 1024;

function problem(file) {
  if (!TYPES.some((t) => file.name.toLowerCase().endsWith(t))) return "Upload a PDF, DOCX or TXT file.";
  if (file.size > MAX_BYTES) return "The file must be 2 MB or smaller.";
  return null;
}

export default function ResumeUpload({ onSubmit }) {
  const [file, setFile] = useState(null);
  const [error, setError] = useState(null);
  const [dragging, setDragging] = useState(false);

  function choose(next) {
    if (!next) return;
    const message = problem(next);
    setError(message);
    setFile(message ? null : next);
  }

  return (
    <form onSubmit={(e) => { e.preventDefault(); if (file) onSubmit(file); }} className="card flex flex-col gap-4">
      <label
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => { e.preventDefault(); setDragging(false); choose(e.dataTransfer.files[0]); }}
        className={`flex cursor-pointer flex-col items-center gap-2 rounded-lg border border-dashed px-4 py-12 text-center has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-primary ${dragging ? "border-primary bg-primary-soft" : "border-line bg-well hover:border-primary/60"}`}
      >
        <Icon name="upload_file" className="text-[36px] text-primary" />
        <span className="break-all font-semibold">{file ? file.name : "Drop your resume here or click to choose"}</span>
        <span className="text-[13px] text-muted">PDF, DOCX or TXT, up to 2 MB</span>
        <input type="file" accept={TYPES.join(",")} className="sr-only" onChange={(e) => choose(e.target.files[0])} />
      </label>
      {error && <p role="alert" className="text-[13px] text-danger-ink">{error}</p>}
      <p className="text-[13px] text-muted">
        Your resume is sent to the Groq AI service to be reviewed. Email and phone numbers are removed first, and the file isn't saved.
      </p>
      <button type="submit" className="btn-primary w-full !py-3.5" disabled={!file}>Review my resume</button>
    </form>
  );
}
