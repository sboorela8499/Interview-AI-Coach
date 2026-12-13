import { Icon } from "./ui";

const LETTERS = ["A", "B", "C", "D"];

/** Radio list while answering; pass `correct` to show the marked result. */
export function Options({ name, options, value, onChange, correct, disabled }) {
  const review = correct !== undefined && correct !== null;
  return (
    <div role="radiogroup" aria-label="Options" className="flex flex-col gap-2.5">
      {options.map((text, i) => {
        const chosen = value === i;
        let style = chosen ? "border-primary bg-primary-soft" : "border-line bg-well";
        if (review) style = i === correct ? "border-success/60 bg-success-soft" : chosen ? "border-danger-line bg-danger-soft" : "border-line bg-well";
        return (
          <label key={i} className={`flex items-center gap-3 rounded-md border px-4 py-3 ${style} ${onChange && !disabled ? "cursor-pointer hover:border-primary/60" : ""} has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-primary`}>
            <input type="radio" name={name} className="sr-only" checked={chosen} disabled={disabled || !onChange} onChange={() => onChange?.(i)} />
            <span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full font-mono text-xs ${chosen ? "bg-primary text-onprimary" : "bg-raised text-muted"}`}>{LETTERS[i]}</span>
            <span className="flex-1 whitespace-pre-wrap break-words">{text}</span>
            {review && i === correct && <span className="flex items-center gap-1 text-xs text-success-ink"><Icon name="check_circle" />Correct answer</span>}
            {review && chosen && i !== correct && <span className="flex items-center gap-1 text-xs text-danger-ink"><Icon name="cancel" />Your answer</span>}
          </label>
        );
      })}
    </div>
  );
}
