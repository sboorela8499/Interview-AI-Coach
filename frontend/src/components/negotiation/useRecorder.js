"use client";

import { useEffect, useRef, useState } from "react";
import { createSoundMeter } from "@/components/negotiation/soundMeter";

const MAX_SECONDS = 90;

async function openMicrophone(deviceId) {
  if (deviceId) {
    try {
      return await navigator.mediaDevices.getUserMedia({ audio: { deviceId: { exact: deviceId } } });
    } catch (e) {
      if (e.name === "NotAllowedError") throw e; // otherwise it was unplugged: use the default
    }
  }
  return navigator.mediaDevices.getUserMedia({ audio: true });
}

/** Records from the microphone and hands audio that has sound in it to `onAudio`. */
export function useRecorder(onAudio, { deviceId, onOpen } = {}) {
  const [recording, setRecording] = useState(false);
  const [level, setLevel] = useState(0);
  const [lastRecording, setLastRecording] = useState(null);
  const [error, setError] = useState(null);
  const recorder = useRef(null);
  const timer = useRef(null);
  const handler = useRef(onAudio);
  handler.current = onAudio;

  async function start() {
    setError(null);
    let stream;
    try {
      stream = await openMicrophone(deviceId);
      const microphone = stream.getAudioTracks()[0]?.label || "your microphone";
      const meter = await createSoundMeter(stream, setLevel);
      const media = new MediaRecorder(stream);
      const chunks = [];
      media.ondataavailable = (e) => chunks.push(e.data);
      media.onstop = () => {
        clearTimeout(timer.current);
        const silent = meter.heardNothing();
        meter.close();
        stream.getTracks().forEach((t) => t.stop());
        setRecording(false);
        const audio = new Blob(chunks, { type: media.mimeType });
        if (media.discarded || !audio.size) return;
        setLastRecording(URL.createObjectURL(audio));
        if (silent) {
          setError({ message: `No sound came from ${microphone}. Choose another microphone below, or check it isn't muted, then try again.` });
        } else {
          handler.current(audio);
        }
      };
      media.start();
      recorder.current = media;
      timer.current = setTimeout(() => media.state === "recording" && media.stop(), MAX_SECONDS * 1000);
      setRecording(true);
      onOpen?.();
    } catch {
      stream?.getTracks().forEach((t) => t.stop());
      setError({ message: "Couldn't use the microphone. Allow access in your browser, or type your reply instead." });
    }
  }

  const stop = () => recorder.current?.state === "recording" && recorder.current.stop();

  // Free the previous clip when a new one replaces it, or on leaving the page.
  useEffect(() => () => lastRecording && URL.revokeObjectURL(lastRecording), [lastRecording]);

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

  return { recording, level, lastRecording, error, start, stop };
}
