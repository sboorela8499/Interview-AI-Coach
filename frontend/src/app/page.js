import Link from "next/link";
import { Icon } from "@/components/ui";

const STEPS = [
  ["tune", "Pick a topic", "Choose one of five topics and Easy, Medium or Hard."],
  ["forum", "Answer 6 questions", "Freshly written by AI: multiple choice, or code for DSA."],
  ["monitoring", "Get your report", "The AI scores you out of 100 and says what to revise."],
];
const TOPICS = ["Python", "SQL", "Java", "DSA", "System Design"];

export default function Home() {
  return (
    <div className="flex flex-col gap-4">
      <section className="card relative overflow-hidden !p-8 sm:!p-12">
        <div className="pointer-events-none absolute -right-20 -top-24 h-72 w-72 rounded-full bg-primary/25 blur-3xl" aria-hidden="true" />
        <div className="pointer-events-none absolute -bottom-28 right-32 h-64 w-64 rounded-full bg-violet/20 blur-3xl" aria-hidden="true" />
        <h1 className="relative max-w-xl text-4xl font-light leading-tight sm:text-5xl">Practise technical interviews with an AI coach</h1>
        <p className="relative mt-4 max-w-lg text-base text-muted">Pick answers or write code, then see exactly where you stand and what to study next.</p>
        <div className="relative mt-7 flex flex-wrap gap-3">
          <Link href="/interview/new" className="btn-primary">Start practising</Link>
          <Link href="/dashboard" className="btn-ghost">Open dashboard</Link>
        </div>
      </section>
      <section className="grid gap-4 md:grid-cols-3" aria-label="How it works">
        {STEPS.map(([icon, title, text], i) => (
          <div key={title} className="card">
            <Icon name={icon} className="text-[28px] text-primary" />
            <h2 className="mt-3 text-[17px] font-semibold">{i + 1}. {title}</h2>
            <p className="mt-1 text-muted">{text}</p>
          </div>
        ))}
      </section>
      <section className="card">
        <h2 className="mb-4 text-[17px] font-semibold">Topics</h2>
        <div className="flex flex-wrap gap-2">
          {TOPICS.map((t) => (
            <Link key={t} href={`/interview/new?topic=${encodeURIComponent(t)}`} className="btn-ghost">{t}</Link>
          ))}
        </div>
      </section>
    </div>
  );
}
