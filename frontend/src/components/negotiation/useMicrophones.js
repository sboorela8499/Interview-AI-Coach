"use client";

import { useCallback, useEffect, useState } from "react";

const KEY = "microphoneId";

/** The available microphones and the one the user picked. Names appear once access is allowed. */
export function useMicrophones() {
  const [devices, setDevices] = useState([]);
  const [deviceId, setDeviceId] = useState("");

  const refresh = useCallback(async () => {
    const all = (await navigator.mediaDevices?.enumerateDevices?.()) ?? [];
    setDevices(all.filter((d) => d.kind === "audioinput" && d.label && d.deviceId !== "default"));
  }, []);

  useEffect(() => {
    setDeviceId(localStorage.getItem(KEY) || "");
    refresh();
    navigator.mediaDevices?.addEventListener?.("devicechange", refresh);
    return () => navigator.mediaDevices?.removeEventListener?.("devicechange", refresh);
  }, [refresh]);

  const choose = (id) => {
    localStorage.setItem(KEY, id);
    setDeviceId(id);
  };

  return { devices, deviceId, choose, refresh };
}
