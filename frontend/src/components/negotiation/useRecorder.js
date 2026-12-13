"use client";

import { useEffect, useRef, useState } from "react";

const MAX_SECONDS = 90;

/** Records from the microphone and hands the finished audio to `onAudio`. */
export function useRecorder(onAudio) {
  const [recording, setRecording] = useState(false);
  const [error, setError] = useState(null);
  const recorder = useRef(null);
  const timer = useRef(null);
  const handler = useRef(onAudio);
  handler.current = onAudio;

  async function start() {
    setError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const media = new MediaRecorder(stream);
      const chunks = [];
      media.ondataavailable = (e) => chunks.push(e.data);
      media.onstop = () => {
        clearTimeout(timer.current);
        stream.getTracks().forEach((t) => t.stop());
        setRecording(false);
        const audio = new Blob(chunks, { type: media.mimeType });
        if (!media.discarded && audio.size) handler.current(audio);
      };
      media.start();
      recorder.current = media;
      timer.current = setTimeout(() => media.state === "recording" && media.stop(), MAX_SECONDS * 1000);
      setRecording(true);
    } catch {
      setError({ message: "Couldn't use the microphone. Allow access in your browser, or type your reply instead." });
    }
  }

  const stop = () => recorder.current?.state === "recording" && recorder.current.stop();

  // Leaving the page releases the microphone and discards the audio.
  useEffect(
    () => () => {
      if (recorder.current?.state === "recording") {
        recorder.current.discarded = true;
        recorder.current.stop();
      }
    },
    [],
  );

  return { recording, error, start, stop };
}
