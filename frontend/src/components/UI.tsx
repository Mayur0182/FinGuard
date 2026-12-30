import React from 'react';
import { AlertTriangle, CheckCircle2, Info, Loader2 } from 'lucide-react';

export const DataBadge: React.FC<{ type: 'official' | 'synthetic' | 'hypothetical'; label?: string }> = ({ type, label }) => {
  const cfg = {
    official: {
      cls: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
      text: label || 'OFFICIAL RBI / PARLIAMENT DATA',
    },
    synthetic: {
      cls: 'bg-amber-500/15 text-amber-400 border-amber-500/30',
      text: label || 'SYNTHETIC KAGGLE CC0 — RESEARCH SIMULATION',
    },
    hypothetical: {
      cls: 'bg-indigo-500/15 text-indigo-300 border-indigo-500/30',
      text: label || 'HYPOTHETICAL SCENARIO — NOT REAL LENDING',
    },
  }[type];

  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-semibold tracking-wide border ${cfg.cls}`}>
      <span className="w-1.5 h-1.5 rounded-full bg-current" />
      {cfg.text}
    </span>
  );
};

export const KpiCard: React.FC<{
  title: string;
  value: string;
  subtitle?: string;
  accent?: string;
  badge?: string;
}> = ({ title, value, subtitle, accent = '#38BDF8', badge }) => (
  <div className="bg-white dark:bg-[#111F33] border border-slate-200 dark:border-slate-800/80 rounded-xl p-4 shadow-sm hover:border-sky-500/40 transition-colors">
    <div className="flex items-center justify-between gap-2 mb-1.5">
      <span className="text-xs font-medium text-slate-500 dark:text-[#94A3B8] uppercase tracking-wider">{title}</span>
      {badge && (
        <span className="text-[10px] font-semibold px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
          {badge}
        </span>
      )}
    </div>
    <div className="text-2xl font-bold tabular-nums tracking-tight text-slate-900 dark:text-[#F8FAFC]" style={{ borderLeft: `3px solid ${accent}`, paddingLeft: '10px' }}>
      {value}
    </div>
    {subtitle && <p className="text-xs text-slate-500 dark:text-[#94A3B8] mt-1.5 truncate">{subtitle}</p>}
  </div>
);

export const SectionCard: React.FC<{
  title: string;
  subtitle?: string;
  right?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}> = ({ title, subtitle, right, children, className = '' }) => (
  <div className={`bg-white dark:bg-[#111F33] border border-slate-200 dark:border-slate-800/80 rounded-xl p-5 shadow-sm ${className}`}>
    <div className="flex flex-wrap items-start justify-between gap-3 mb-4">
      <div>
        <h3 className="text-sm font-semibold text-slate-900 dark:text-[#F8FAFC]">{title}</h3>
        {subtitle && <p className="text-xs text-slate-500 dark:text-[#94A3B8] mt-0.5">{subtitle}</p>}
      </div>
      {right}
    </div>
    {children}
  </div>
);

export const NoticeBanner: React.FC<{ variant?: 'info' | 'warning' | 'success'; text: string }> = ({ variant = 'info', text }) => {
  const styles = {
    info: 'bg-sky-500/10 border-sky-500/30 text-sky-700 dark:text-sky-300',
    warning: 'bg-amber-500/10 border-amber-500/30 text-amber-800 dark:text-amber-300',
    success: 'bg-emerald-500/10 border-emerald-500/30 text-emerald-800 dark:text-emerald-300',
  }[variant];
  const Icon = variant === 'warning' ? AlertTriangle : variant === 'success' ? CheckCircle2 : Info;
  return (
    <div className={`flex items-start gap-2.5 px-3.5 py-2.5 rounded-lg border text-xs leading-relaxed ${styles}`}>
      <Icon className="w-4 h-4 shrink-0 mt-0.5" />
      <span>{text}</span>
    </div>
  );
};

export const LoadingState: React.FC<{ label?: string }> = ({ label = 'Loading verified analytics...' }) => (
  <div className="flex items-center justify-center py-20 gap-3 text-slate-400 text-sm">
    <Loader2 className="w-5 h-5 animate-spin text-[#38BDF8]" />
    <span>{label}</span>
  </div>
);

export const ErrorState: React.FC<{ message: string }> = ({ message }) => (
  <div className="p-6 rounded-xl bg-red-500/10 border border-red-500/30 text-red-400 text-sm">
    <strong>Error loading module:</strong> {message}
  </div>
);
