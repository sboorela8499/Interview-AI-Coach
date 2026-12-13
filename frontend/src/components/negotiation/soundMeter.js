/** Watches how loud a microphone stream is, so silence is never sent to be transcribed. */

const SILENT_PEAK = 0.01; // speech is far louder than this, even on a quiet microphone

export async function createSoundMeter(stream, onLevel) {
  let context;
  try {
    context = new AudioContext();
    await context.resume();
  } catch {
    context = null;
  }
  if (context?.state !== "running") {
    // Can't measure here: never call a recording silent on a guess.
    context?.close();
    return { heardNothing: () => false, close: () => {} };
  }

  const analyser = context.createAnalyser();
  context.createMediaStreamSource(stream).connect(analyser);
  const samples = new Float32Array(analyser.fftSize);
  let loudest = 0;

  const timer = setInterval(() => {
    analyser.getFloatTimeDomainData(samples);
    const peak = samples.reduce((max, s) => Math.max(max, Math.abs(s)), 0);
    loudest = Math.max(loudest, peak);
    onLevel(Math.min(1, peak * 4));
  }, 50);

  return {
    heardNothing: () => loudest < SILENT_PEAK,
    close() {
      clearInterval(timer);
      context.close();
      onLevel(0);
    },
  };
}
