import React, { useEffect, useState } from 'react';
import {
  Activity,
  BarChart3,
  Brain,
  Building2,
  ChevronLeft,
  ChevronRight,
  CreditCard,
  Database,
  FileBarChart2,
  FlaskConical,
  LayoutDashboard,
  Map,
  Moon,
  SearchCode,
  Settings,
  Shield,
  ShieldAlert,
  Sparkles,
  Sun,
  TrendingUp,
  Users,
} from 'lucide-react';
import {
  BankingIntelligencePage,
  CreditRiskNpaPage,
  DigitalPaymentsPage,
  ExecutiveOverviewPage,
  GeospatialPage,
} from './pages/CorePages';
import {
  CustomerSegmentationPage,
  DataQualityPage,
  ExplainableAIPage,
  FinancialForecastingPage,
  FraudDetectionPage,
  FraudInvestigationPage,
  ModelLaboratoryPage,
  ReportsPage,
  SettingsPage,
  SqlAnalyticsPage,
  StatisticalResearchPage,
} from './pages/MLAndAnalyticsPages';
import { apiGet } from './api';

type PageId =
  | 'executive'
  | 'banking'
  | 'payments'
  | 'geospatial'
  | 'fraud_detection'
  | 'fraud_investigation'
  | 'credit_risk'
  | 'segmentation'
  | 'forecasting'
  | 'sql'
  | 'statistics'
  | 'model_lab'
  | 'xai'
  | 'data_quality'
  | 'reports'
  | 'settings';

const NAV_ITEMS: { id: PageId; label: string; icon: React.FC<any>; group: string }[] = [
  { id: 'executive', label: 'Executive Overview', icon: LayoutDashboard, group: 'Core Intelligence' },
  { id: 'banking', label: 'Indian Banking Intelligence', icon: Building2, group: 'Core Intelligence' },
  { id: 'payments', label: 'Digital Payments', icon: CreditCard, group: 'Core Intelligence' },
  { id: 'geospatial', label: 'Geospatial Analytics', icon: Map, group: 'Core Intelligence' },
  { id: 'fraud_detection', label: 'Fraud Detection', icon: ShieldAlert, group: 'Risk & ML' },
  { id: 'fraud_investigation', label: 'Fraud Investigation', icon: SearchCode, group: 'Risk & ML' },
  { id: 'credit_risk', label: 'Credit Risk and NPA', icon: Activity, group: 'Risk & ML' },
  { id: 'segmentation', label: 'Customer Segmentation', icon: Users, group: 'Risk & ML' },
  { id: 'forecasting', label: 'Financial Forecasting', icon: TrendingUp, group: 'Risk & ML' },
  { id: 'sql', label: 'SQL Analytics', icon: Database, group: 'Engineering & XAI' },
  { id: 'statistics', label: 'Statistical Research', icon: BarChart3, group: 'Engineering & XAI' },
  { id: 'model_lab', label: 'Model Laboratory', icon: FlaskConical, group: 'Engineering & XAI' },
  { id: 'xai', label: 'Explainable AI', icon: Brain, group: 'Engineering & XAI' },
  { id: 'data_quality', label: 'Data Quality', icon: Sparkles, group: 'Governance' },
  { id: 'reports', label: 'Reports', icon: FileBarChart2, group: 'Governance' },
  { id: 'settings', label: 'Settings', icon: Settings, group: 'Governance' },
];

export default function App() {
  const [page, setPage] = useState<PageId>(() => (new URLSearchParams(window.location.search).get('page') as PageId) || 'executive');
  const [collapsed, setCollapsed] = useState(false);
  const [dark, setDark] = useState(true);
  const [apiOk, setApiOk] = useState<boolean | null>(null);

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark);
  }, [dark]);

  useEffect(() => {
    apiGet('/api/health').then((r) => setApiOk(r.status === 'ok')).catch(() => setApiOk(false));
  }, []);

  const currentNav = NAV_ITEMS.find((n) => n.id === page)!;

  const renderPage = () => {
    switch (page) {
      case 'executive': return <ExecutiveOverviewPage />;
      case 'banking': return <BankingIntelligencePage />;
      case 'payments': return <DigitalPaymentsPage />;
      case 'geospatial': return <GeospatialPage />;
      case 'fraud_detection': return <FraudDetectionPage />;
      case 'fraud_investigation': return <FraudInvestigationPage />;
      case 'credit_risk': return <CreditRiskNpaPage />;
      case 'segmentation': return <CustomerSegmentationPage />;
      case 'forecasting': return <FinancialForecastingPage />;
      case 'sql': return <SqlAnalyticsPage />;
      case 'statistics': return <StatisticalResearchPage />;
      case 'model_lab': return <ModelLaboratoryPage />;
      case 'xai': return <ExplainableAIPage />;
      case 'data_quality': return <DataQualityPage />;
      case 'reports': return <ReportsPage />;
      case 'settings': return <SettingsPage dark={dark} setDark={setDark} />;
    }
  };

  return (
    <div className="min-h-screen flex bg-slate-50 dark:bg-[#080F1C] text-slate-900 dark:text-[#F8FAFC]">
      {/* Collapsible Left Sidebar */}
      <aside className={`${collapsed ? 'w-16' : 'w-64'} shrink-0 bg-white dark:bg-[#0D1728] border-r border-slate-200 dark:border-slate-800/80 flex flex-col transition-all duration-200`}>
        <div className="h-14 px-3.5 flex items-center justify-between border-b border-slate-200 dark:border-slate-800/80">
          <div className="flex items-center gap-2.5 overflow-hidden">
            <div className="w-8 h-8 rounded-lg bg-[#38BDF8]/15 border border-[#38BDF8]/40 flex items-center justify-center shrink-0">
              <Shield className="w-4 h-4 text-[#38BDF8]" />
            </div>
            {!collapsed && (
              <div className="truncate">
                <div className="text-sm font-bold tracking-tight">FinGuard India 360</div>
                <div className="text-[10px] text-slate-400">RBI & Fintech Intelligence</div>
              </div>
            )}
          </div>
          <button onClick={() => setCollapsed(!collapsed)} className="p-1 rounded hover:bg-slate-800 text-slate-400" title="Toggle sidebar">
            {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto py-3 px-2 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = page === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setPage(item.id)}
                title={item.label}
                className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-xs font-medium transition-colors ${
                  active
                    ? 'bg-[#38BDF8]/15 text-[#38BDF8] border border-[#38BDF8]/30'
                    : 'text-slate-600 dark:text-[#94A3B8] hover:bg-slate-100 dark:hover:bg-slate-800/50 hover:text-slate-900 dark:hover:text-white'
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                {!collapsed && <span className="truncate">{item.label}</span>}
              </button>
            );
          })}
        </nav>

        {!collapsed && (
          <div className="p-3 border-t border-slate-200 dark:border-slate-800/80 text-[10px] text-slate-400">
            <div className="flex items-center gap-1.5">
              <span className={`w-2 h-2 rounded-full ${apiOk ? 'bg-emerald-400' : 'bg-amber-400'}`} />
              <span>{apiOk ? 'FastAPI + DuckDB Connected' : 'Connecting API...'}</span>
            </div>
          </div>
        )}
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-14 px-6 bg-white/80 dark:bg-[#0D1728]/80 backdrop-blur border-b border-slate-200 dark:border-slate-800/80 flex items-center justify-between gap-4 sticky top-0 z-10">
          <div>
            <h1 className="text-base font-bold tracking-tight">{currentNav.label}</h1>
            <p className="text-[11px] text-slate-500 dark:text-[#94A3B8]">FinGuard India 360 • {currentNav.group}</p>
          </div>
          <div className="flex items-center gap-2.5">
            <a href="/docs" target="_blank" rel="noreferrer" className="text-xs px-2.5 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 hover:border-[#38BDF8] text-slate-600 dark:text-slate-300">
              OpenAPI Docs
            </a>
            <button onClick={() => setDark(!dark)} className="p-2 rounded-lg border border-slate-300 dark:border-slate-700 hover:border-[#38BDF8]" title="Toggle theme">
              {dark ? <Sun className="w-4 h-4 text-amber-300" /> : <Moon className="w-4 h-4 text-slate-700" />}
            </button>
          </div>
        </header>

        <main className="flex-1 p-6 max-w-[1600px] w-full mx-auto">
          {renderPage()}
        </main>
      </div>
    </div>
  );
}
