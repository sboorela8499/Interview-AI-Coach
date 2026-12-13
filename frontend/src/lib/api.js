"use client";

import { useCallback, useEffect, useState } from "react";

import { clearSession, getSession } from "@/lib/session";

const BASE = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(code, message, status) {
    super(message);
    this.code = code;
    this.status = status;
  }
}

// Anonymous id that keeps this browser's history separate. Not authentication.
function clientId() {
  let id = localStorage.getItem("clientId");
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem("clientId", id);
  }
  return id;
}

async function request(path, { method = "GET", body } = {}) {
  const isForm = typeof FormData !== "undefined" && body instanceof FormData;
  const token = getSession()?.token;
  let res;
  try {
    res = await fetch(`${BASE}/api/v1${path}`, {
      method,
      cache: "no-store",
      headers: { "X-Client-Id": clientId(), ...(token && { Authorization: `Bearer ${token}` }), ...(body && !isForm && { "Content-Type": "application/json" }) },
      body: isForm ? body : body && JSON.stringify(body),
    });
  } catch {
    throw new ApiError("network", "Can't reach the server. Check your connection and try again.", 0);
  }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    if (data?.error?.code === "sign_in_required") {
      // The session expired: sign in again and come back.
      clearSession();
      window.location.assign(`/login?next=${encodeURIComponent(window.location.pathname)}`);
    }
    throw new ApiError(data?.error?.code || "internal_error", data?.error?.message || "Something went wrong.", res.status);
  }
  return data;
}

const reportsInFlight = new Map();

export const api = {
  authConfig: () => request("/auth/config"),
  signInWithGoogle: (credential) => request("/auth/google", { method: "POST", body: { credential, anonymous_id: clientId() } }),
  topics: () => request("/topics"),
  start: (topic, difficulty) => request("/interviews", { method: "POST", body: { topic, difficulty } }),
  interview: (id) => request(`/interviews/${encodeURIComponent(id)}`),
  answer: (id, body) => request(`/interviews/${encodeURIComponent(id)}/answers`, { method: "POST", body }),
  // Share one in-flight request so a double mount never scores an interview twice.
  report: (id) => {
    if (!reportsInFlight.has(id)) {
      const p = request(`/interviews/${encodeURIComponent(id)}/report`, { method: "POST" });
      reportsInFlight.set(id, p.finally(() => reportsInFlight.delete(id)));
    }
    return reportsInFlight.get(id);
  },
  remove: (id) => request(`/interviews/${encodeURIComponent(id)}`, { method: "DELETE" }),
  sessions: () => request("/sessions"),
  stats: () => request("/stats"),
  reviewResume: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("/resume/review", { method: "POST", body: form });
  },
  startNegotiation: (body) => request("/negotiations", { method: "POST", body }),
  negotiation: (id) => request(`/negotiations/${encodeURIComponent(id)}`),
  negotiationSay: (id, text) => request(`/negotiations/${encodeURIComponent(id)}/messages`, { method: "POST", body: { text } }),
  negotiationFeedback: (id) => request(`/negotiations/${encodeURIComponent(id)}/feedback`, { method: "POST" }),
  transcribe: (blob) => {
    const form = new FormData();
    const extension = blob.type.includes("mp4") ? "mp4" : blob.type.includes("ogg") ? "ogg" : "webm";
    form.append("file", blob, `reply.${extension}`);
    return request("/negotiations/transcribe", { method: "POST", body: form });
  },
  questions: () => request("/questions"),
  bookmarks: () => request("/bookmarks"),
  addBookmark: (b) => request("/bookmarks", { method: "POST", body: b }),
  removeBookmark: (id) => request(`/bookmarks/${encodeURIComponent(id)}`, { method: "DELETE" }),
};

export function useLoad(loader) {
  const [state, setState] = useState({ data: null, error: null, loading: true });
  const load = useCallback(async () => {
    setState((s) => ({ ...s, error: null, loading: true }));
    try {
      setState({ data: await loader(), error: null, loading: false });
    } catch (error) {
      setState({ data: null, error, loading: false });
    }
  }, [loader]);
  useEffect(() => {
    load();
  }, [load]);
  return { ...state, reload: load, setData: (data) => setState((s) => ({ ...s, data })) };
}

export function useBookmarks() {
  const [items, setItems] = useState([]);
  const [error, setError] = useState(null);
  useEffect(() => {
    api.bookmarks().then(setItems).catch(setError);
  }, []);
  const find = (question) => items.find((b) => b.question === question);
  const toggle = async (topic, difficulty, question) => {
    setError(null);
    try {
      const existing = find(question);
      if (existing) {
        await api.removeBookmark(existing.id);
        setItems((list) => list.filter((b) => b.id !== existing.id));
      } else {
        const added = await api.addBookmark({ topic, difficulty, question });
        setItems((list) => [added, ...list]);
      }
    } catch (e) {
      setError(e);
    }
  };
  return { items, has: (q) => Boolean(find(q)), toggle, error };
}

export const formatDate = (iso) =>
  new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
