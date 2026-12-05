import { cloneElement, isValidElement, useId, type ButtonHTMLAttributes, type InputHTMLAttributes, type ReactElement, type ReactNode, type SelectHTMLAttributes } from 'react';
import { useFormError } from './formError';

export function Card({ title, actions, children, className = '' }: { title?: ReactNode; actions?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`min-w-0 rounded-card border border-line bg-white p-3 ${className}`}>
      {(title || actions) && (
        <header className="mb-2 flex flex-wrap items-center justify-between gap-1">
          {title && <h2 className="text-base text-text">{title}</h2>}
          {actions && <div className="flex flex-wrap gap-1">{actions}</div>}
        </header>
      )}
      {children}
    </section>
  );
}

type BtnProps = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: 'primary' | 'secondary' | 'danger' | 'ghost' };
export function Button({ variant = 'primary', className = '', ...p }: BtnProps) {
  const v = {
    primary: 'bg-primary text-white hover:bg-primaryDark',
    secondary: 'border border-primary text-primary bg-white hover:bg-soft',
    danger: 'border border-error text-error bg-white hover:bg-errorBg',
    ghost: 'text-primary hover:bg-soft',
  }[variant];
  return <button className={`min-h-[44px] rounded-btn px-2 text-sm font-semibold disabled:opacity-50 ${v} ${className}`} {...p} />;
}

/** Visible label + the field's server error, linked with aria-describedby / aria-invalid (Guidelines §7). */
export function Field({ label, name, error: explicit, children }: { label: string; name?: string; error?: string; children: ReactNode }) {
  const id = useId();
  const formError = useFormError();
  const error = explicit ?? (name ? formError?.fieldError(name) : undefined);
  const control = isValidElement(children) && error
    ? cloneElement(children as ReactElement<{ 'aria-describedby'?: string; 'aria-invalid'?: boolean }>, { 'aria-describedby': `${id}-err`, 'aria-invalid': true })
    : children;
  return (
    <label className="flex flex-col gap-1 text-sm">
      <span className="font-semibold text-text">{label}</span>
      {control}
      {error && <span id={`${id}-err`} className="text-xs text-error">! {error}</span>}
    </label>
  );
}
const inputCls = 'min-h-[44px] rounded-btn border border-line bg-white px-1 text-sm text-text';
export const Input = (p: InputHTMLAttributes<HTMLInputElement>) => <input className={inputCls} {...p} />;
export const Select = (p: SelectHTMLAttributes<HTMLSelectElement>) => <select className={inputCls} {...p} />;

export function PageHeader({ title, actions }: { title: string; actions?: ReactNode }) {
  return (
    <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
      <h1 className="text-xl text-text">{title}</h1>
      {actions && <div className="flex flex-wrap gap-1">{actions}</div>}
    </div>
  );
}

export function Table({ head, children }: { head: ReactNode[]; children: ReactNode }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-start text-sm">
        <thead><tr className="border-b border-line text-muted">{head.map((h, i) => <th key={i} className="p-1 text-start font-semibold">{h}</th>)}</tr></thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}
export const Td = ({ children, className = '' }: { children: ReactNode; className?: string }) => <td className={`border-b border-line p-1 align-top ${className}`}>{children}</td>;
