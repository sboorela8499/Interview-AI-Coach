// The signed-in session, kept in this browser. Tokens are sent as a header, not a cookie,
// because the site and the API are on different domains.
const KEY = "session";

export function getSession() {
  if (typeof window === "undefined") return null;
  try {
    return JSON.parse(localStorage.getItem(KEY));
  } catch {
    return null;
  }
}

export const saveSession = (session) => localStorage.setItem(KEY, JSON.stringify(session));
export const clearSession = () => localStorage.removeItem(KEY);

/** Only ever return to a page of this site after signing in. */
export function safeNext(next) {
  return next && next.startsWith("/") && !next.startsWith("//") && !next.startsWith("/login") && !next.includes("\\") ? next : "/dashboard";
}
