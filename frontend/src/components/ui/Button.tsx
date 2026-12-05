import type { ButtonHTMLAttributes } from "react";
import { Link } from "react-router";
import type { LinkProps } from "react-router";

type Variant = "primary" | "secondary";
const base =
  "inline-flex min-h-12 items-center justify-center gap-2 rounded-full px-6 py-3 text-sm font-bold transition-colors disabled:cursor-not-allowed disabled:opacity-50";
const variants: Record<Variant, string> = {
  primary: "bg-ripple-red text-white hover:bg-[#84232b]",
  secondary: "border border-ripple-red text-ripple-red hover:bg-ripple-rose",
};

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant };
type ButtonLinkProps = LinkProps & { variant?: Variant };

export function Button({ variant = "primary", className = "", type = "button", ...props }: ButtonProps) {
  return <button type={type} className={`${base} ${variants[variant]} ${className}`} {...props} />;
}

export function ButtonLink({ variant = "primary", className = "", ...props }: ButtonLinkProps) {
  return <Link className={`${base} ${variants[variant]} ${className}`} {...props} />;
}
