import { useId } from "react";
import type { InputHTMLAttributes } from "react";

type InputProps = InputHTMLAttributes<HTMLInputElement> & {
  label: string;
  error?: string;
};

export function Input({ id, label, error, className = "", ...props }: InputProps) {
  const generatedId = useId();
  const inputId = id ?? generatedId;
  const errorId = `${inputId}-error`;
  const describedBy = [props["aria-describedby"], error && errorId].filter(Boolean).join(" ");

  return (
    <div className="grid gap-2">
      <label htmlFor={inputId} className="text-sm font-bold">{label}</label>
      <input
        {...props}
        id={inputId}
        aria-invalid={error ? true : props["aria-invalid"]}
        aria-describedby={describedBy || undefined}
        className={`min-h-12 w-full rounded-xl border border-[#baaca5] bg-white px-4 py-2 ${className}`}
      />
      {error && <p id={errorId} className="text-sm text-ripple-red">{error}</p>}
    </div>
  );
}
