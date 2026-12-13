"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { AiLoader, ErrorBanner, PageHeader, Segmented, Stages } from "@/components/ui";
import { api, useLoad } from "@/lib/api";

export default function Configure() {
  const router = useRouter();
  const { data, error, loading, reload } = useLoad(api.topics);
  const [topic, setTopic] = useState("");
  const [difficulty, setDifficulty] = useState("Medium");
  const [starting, setStarting] = useState(false);
  const [startError, setStartError] = useState(null);

  // Preselect from links such as /interview/new?topic=SQL&difficulty=Hard
  useEffect(() => {
    const q = new URLSearchParams(window.location.search);
    if (q.get("topic")) setTopic(q.get("topic"));
    if (["Easy", "Medium", "Hard"].includes(q.get("difficulty"))) setDifficulty(q.get("difficulty"));
  }, []);

  const valid = data?.topics.includes(topic);

  async function start(e) {
    e.preventDefault();
    if (!valid) return;
    setStarting(true);
    setStartError(null);
    try {
      // A short minimum wait so the loading state doesn't just flash.
      const [session] = await Promise.all([api.start(topic, difficulty), new Promise((r) => setTimeout(r, 1200))]);
      router.push(`/interview/${session.session_id}/questions`);
    } catch (err) {
      setStartError(err);
      setStarting(false);
    }
  }

  return (
    <div className="mx-auto max-w-[720px]">
      <Stages current="Setup" />
      <PageHeader title="Configure your interview" subtitle="Pick a topic and a difficulty" />
      {starting ? (
        <AiLoader messages={["Asking the AI for fresh questions…", "Writing your questions…", "Almost ready…"]} />
      ) : (
        <form onSubmit={start} className="card flex flex-col gap-6" noValidate>
          <ErrorBanner error={error} onRetry={reload} />
          <ErrorBanner error={startError} />
          <label className="flex flex-col gap-2 text-[13px] font-medium">
            Topic
            <select className="field" value={topic} onChange={(e) => setTopic(e.target.value)} disabled={loading}>
              <option value="">{loading ? "Loading topics…" : "Choose a topic"}</option>
              {data?.topics.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
          </label>
          <div className="flex flex-col gap-2">
            <span className="text-[13px] font-medium">Difficulty</span>
            <Segmented label="Difficulty" options={["Easy", "Medium", "Hard"]} value={difficulty} onChange={setDifficulty} />
          </div>
          <p className="rounded-md border border-line bg-well px-4 py-3 text-[13px] text-muted">
            {data?.questions_per_interview ?? 6} AI-generated questions, one at a time. The AI reviews and scores them after the last answer.
          </p>
          <button type="submit" className="btn-primary w-full !py-3.5" disabled={!valid}>Start interview</button>
        </form>
      )}
    </div>
  );
}
