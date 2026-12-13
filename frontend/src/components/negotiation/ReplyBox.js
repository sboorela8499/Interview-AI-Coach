"use client";

import { useState } from "react";
import { useRecorder } from "@/components/negotiation/useRecorder";
import { stopSpeaking } from "@/components/negotiation/speech";
import { ErrorBanner, Icon } from "@/components/ui";
import { api } from "@/lib/api";

/** Speak, check the text, send. Typing works too. `onSend` resolves to true once sent. */
export default function ReplyBox({ onSend, sending }) {
  const [text, setText] = useState("");
  const [transcribing, setTranscribing] = useState(false);
  const [error, setError] = useState(null);

  const recorder = useRecorder(async (audio) => {
    setTranscribing(true);
    setError(null);
    try {
      const { text: heard } = await api.transcribe(audio);
      setText((t) => (t ? `${t} ${heard}` : heard).slice(0, 1500));
    } catch (e) {
      setError(e);
    } finally {
      setTranscribing(false);
    }
  });

  async function send(e) {
    e.preventDefault();
    if (!text.trim()) return;
    stopSpeaking();
    if (await onSend(text.trim())) setText("");
  }

  const busy = sending || transcribing;
  return (
    <form onSubmit={send} className="card flex flex-col gap-3">
      <ErrorBanner error={recorder.error || error} />
      <button
        type="button"
        onClick={() => {
          stopSpeaking();
          if (recorder.recording) recorder.stop();
          else recorder.start();
        }}
        disabled={busy}
        aria-pressed={recorder.recording}
        className={`${recorder.recording ? "btn bg-danger text-white" : "btn-primary"} w-full !py-3.5`}
      >
        <Icon name={recorder.recording ? "stop_circle" : "mic"} className="text-[22px]" />
        {recorder.recording ? "Stop recording" : transcribing ? "Writing down what you said…" : "Speak your reply"}
      </button>
      <label className="flex flex-col gap-2 text-[13px] font-medium">
        Your reply (check it before sending, or type instead)
        <textarea className="field min-h-24" maxLength={1500} value={text} onChange={(e) => setText(e.target.value)} />
      </label>
      <button type="submit" className="btn-ghost" disabled={busy || recorder.recording || !text.trim()}>
        {sending ? "Sending…" : "Send reply"}
      </button>
      <p className="text-xs text-muted">Recordings are sent to the Groq AI service to be turned into text, and aren't saved.</p>
    </form>
  );
}
