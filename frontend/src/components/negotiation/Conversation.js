import { speak } from "@/components/negotiation/speech";
import { Icon } from "@/components/ui";

export default function Conversation({ messages, counterpart, pending }) {
  return (
    <ol className="flex flex-col gap-3" aria-live="polite">
      {messages.map((m, i) => {
        const mine = m.speaker === "you";
        return (
          <li key={i} className={`flex max-w-[85%] flex-col gap-1 ${mine ? "self-end items-end" : "self-start"}`}>
            <span className="text-xs text-muted">{mine ? "You" : counterpart}</span>
            <p className={`whitespace-pre-wrap break-words rounded-xl border px-4 py-3 ${mine ? "border-primary/40 bg-primary-soft" : "border-line bg-card"}`}>{m.text}</p>
            {!mine && (
              <button type="button" onClick={() => speak(m.text)} className="flex items-center gap-1 text-xs text-muted hover:text-fg">
                <Icon name="volume_up" className="text-[16px]" /> Play
              </button>
            )}
          </li>
        );
      })}
      {pending && (
        <li className="self-start rounded-xl border border-line bg-card px-4 py-4" aria-label={`${counterpart} is replying`}>
          <span className="flex gap-1">
            {[0, 1, 2].map((n) => <span key={n} className="typing-dot h-2 w-2 rounded-full bg-muted" style={{ animationDelay: `${n * 0.15}s` }} />)}
          </span>
        </li>
      )}
    </ol>
  );
}
