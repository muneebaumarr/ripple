import { useId } from "react";
import type { SelectHTMLAttributes } from "react";

type Option = { value: string; label: string };

export function Select({ label, options, id, ...props }: SelectHTMLAttributes<HTMLSelectElement> & { label: string; options: readonly Option[] }) {
  const generated = useId();
  const inputId = id ?? generated;
  return (
    <div className="grid gap-2">
      <label htmlFor={inputId} className="text-sm font-bold">{label}</label>
      <select {...props} id={inputId} className="field-control">
        {options.map(({ value, label }) => <option key={value} value={value}>{label}</option>)}
      </select>
    </div>
  );
}
