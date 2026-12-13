"use client";

import { useState } from "react";
import { Segmented } from "@/components/ui";

const SCENARIOS = { "Ask for a raise": "raise", "New job offer": "new_job" };

export default function SetupForm({ onStart }) {
  const [scenario, setScenario] = useState("Ask for a raise");
  const [difficulty, setDifficulty] = useState("Medium");
  const [form, setForm] = useState({ role: "", currency: "", current_salary: "", target_salary: "", background: "" });
  const set = (name) => (e) => setForm((f) => ({ ...f, [name]: e.target.value }));

  const current = Number(form.current_salary);
  const target = Number(form.target_salary);
  const tooLow = current > 0 && target > 0 && target <= current;
  const valid = form.role.trim() && form.currency.trim() && current > 0 && target > current;
  const newJob = SCENARIOS[scenario] === "new_job";

  function submit(e) {
    e.preventDefault();
    if (valid) onStart({ ...form, scenario: SCENARIOS[scenario], difficulty, current_salary: current, target_salary: target });
  }

  const field = (name, label, props) => (
    <label className="flex flex-col gap-2 text-[13px] font-medium">
      {label}
      <input className="field" value={form[name]} onChange={set(name)} {...props} />
    </label>
  );

  return (
    <form onSubmit={submit} className="card flex flex-col gap-5" noValidate>
      <Segmented label="Situation" options={Object.keys(SCENARIOS)} value={scenario} onChange={setScenario} />
      {field("role", newJob ? "Role you're being offered" : "Your role", { maxLength: 80, placeholder: "Backend engineer" })}
      {field("currency", "Salary unit", { maxLength: 80, placeholder: "INR lakhs per year, or USD per year" })}
      <div className="grid gap-5 sm:grid-cols-2">
        {field("current_salary", "Current salary", { type: "number", min: 0, step: "any", inputMode: "decimal" })}
        {field("target_salary", newJob ? "Expected salary" : "Salary you want", { type: "number", min: 0, step: "any", inputMode: "decimal" })}
      </div>
      {tooLow && <p role="alert" className="text-[13px] text-danger-ink">The salary you want must be higher than your current salary.</p>}
      <label className="flex flex-col gap-2 text-[13px] font-medium">
        Your strengths and achievements (optional)
        <textarea className="field min-h-20" maxLength={1500} value={form.background} onChange={set("background")} placeholder="Used by your coach to judge how well you argued your case." />
      </label>
      <div className="flex flex-col gap-2">
        <span className="text-[13px] font-medium">How tough should they be?</span>
        <Segmented label="Difficulty" options={["Easy", "Medium", "Hard"]} value={difficulty} onChange={setDifficulty} />
      </div>
      <button type="submit" className="btn-primary w-full !py-3.5" disabled={!valid}>Start negotiating</button>
    </form>
  );
}
