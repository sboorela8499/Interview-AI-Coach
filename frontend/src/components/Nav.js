"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/components/auth/AuthGate";

const LINKS = [
  ["/dashboard", "Dashboard"],
  ["/interview/new", "Practise"],
  ["/resume", "Resume"],
  ["/negotiate", "Negotiate"],
  ["/sessions", "My sessions"],
  ["/bookmarks", "Bookmarks"],
  ["/performance", "Performance"],
  ["/questions", "Past questions"],
];

export default function Nav() {
  const path = usePathname();
  const { user, signOut } = useAuth();
  if (path === "/login") return null;
  return (
    <header className="mx-auto flex w-full max-w-5xl flex-wrap items-center justify-between gap-3 px-4 pt-5 sm:px-6">
      <Link href="/" className="flex items-center gap-2.5 font-title text-[17px] font-semibold">
        <span className="h-2.5 w-2.5 rounded-full bg-primary" aria-hidden="true" />
        AI Interview Coach
      </Link>
      {user && (
        <div className="order-last flex w-full items-center justify-end gap-3 text-[13px] text-muted">
          <span className="truncate" title={user.email}>{user.name || user.email}</span>
          <button type="button" onClick={signOut} className="rounded-full border border-line px-3 py-1 font-medium hover:bg-raised hover:text-fg">Sign out</button>
        </div>
      )}
      <nav aria-label="Main" className="flex max-w-full gap-1 overflow-x-auto rounded-full border border-line bg-well p-1">
        {LINKS.map(([href, label]) => {
          const active = href === "/interview/new" ? path.startsWith("/interview") : path.startsWith(href);
          return (
            <Link
              key={href}
              href={href}
              aria-current={active ? "page" : undefined}
              className={`whitespace-nowrap rounded-full px-3.5 py-1.5 text-[13px] font-medium ${active ? "bg-primary text-onprimary" : "text-muted hover:text-fg"}`}
            >
              {label}
            </Link>
          );
        })}
      </nav>
    </header>
  );
}
