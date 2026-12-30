import React, { useEffect, useState } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Calculator, Download, MapPin, Search, ShieldCheck } from 'lucide-react';
import { apiGet, apiPost, fmtINR, fmtNum } from '../api';
import { DataBadge, ErrorState, KpiCard, LoadingState, NoticeBanner, SectionCard } from '../components/UI';

const CHART_TOOLTIP = {
  contentStyle: { backgroundColor: '#0D1728', border: '1px solid #1E293B', borderRadius: 8, fontSize: 12, color: '#F8FAFC' },
  itemStyle: { color: '#F8FAFC' },
};

/* ==================== 1. EXECUTIVE OVERVIEW ==================== */
export const ExecutiveOverviewPage: React.FC = () => {
  const [fy, setFy] = useState('2024-25');
  const [bankGroup, setBankGroup] = useState('Scheduled Commercial Banks');
  const [data, setData] = useState<any>(null);
  const [err, setErr] = useState('');

  useEffect(() => {
    setErr('');
    apiGet(`/api/executive/overview?fy=${encodeURIComponent(fy)}&bank_group=${encodeURIComponent(bankGroup)}`)
      .then(setData)
      .catch((e) => setErr(e.message));
  }, [fy, bankGroup]);

  if (err) return <ErrorState message={err} />;
  if (!data) return <LoadingState />;

  const k = data.kpis;
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <DataBadge type="official" />
          <span className="text-xs text-slate-400">
            Official Rows: <strong className="text-slate-200">{fmtNum(k.official_rows)}</strong> | Separate Synthetic Rows:{' '}
            <strong className="text-amber-300">{fmtNum(k.synthetic_rows)}</strong>
          </span>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={fy}
            onChange={(e) => setFy(e.target.value)}
            className="bg-white dark:bg-[#111F33] border border-slate-300 dark:border-slate-700 rounded-lg px-3 py-1.5 text-xs font-medium"
          >
            {data.available_fys.map((f: string) => (
              <option key={f} value={f}>FY {f}</option>
            ))}
          </select>
          <select
            value={bankGroup}
            onChange={(e) => setBankGroup(e.target.value)}
            className="bg-white dark:bg-[#111F33] border border-slate-300 dark:border-slate-700 rounded-lg px-3 py-1.5 text-xs font-medium"
          >
            {data.available_bank_groups.map((bg: string) => (
              <option key={bg} value={bg}>{bg}</option>
            ))}
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard title="Banks Analyzed" value={fmtNum(k.banks_analyzed)} subtitle="Rajya Sabha Q18 (Annex 1 & 2)" accent="#38BDF8" badge="OFFICIAL" />
        <KpiCard
          title={`Reported Frauds (FY ${data.selected_fy})`}
          value={fmtNum(k.reported_fraud_cases)}
          subtitle={`Amount Involved: ${fmtINR(k.reported_fraud_amount_cr)} Cr`}
          accent="#EF4444"
          badge={k.yoy_fraud_amount_growth_pct != null ? `${k.yoy_fraud_amount_growth_pct > 0 ? '+' : ''}${k.yoy_fraud_amount_growth_pct}% YoY` : 'RBI'}
        />
        <KpiCard
          title="Gross NPA Ratio"
          value={`${k.gross_npa_ratio_pct.toFixed(2)}%`}
          subtitle={`Gross NPA: ${fmtINR(k.gross_npa_cr)} Cr | Net: ${k.net_npa_ratio_pct.toFixed(2)}%`}
          accent="#F59E0B"
          badge={data.selected_bank_group.split(' ')[0]}
        />
        <KpiCard
          title={`UPI Monthly Value (${k.upi_latest_month})`}
          value={`${fmtINR(k.upi_value_cr)} Cr`}
          subtitle={`Vol: ${fmtNum(k.upi_volume_lakh, 1)} Lakh | ATV: ${fmtINR(k.upi_atv_inr, 0)}`}
          accent="#14B8A6"
          badge={`+${k.upi_yoy_value_growth_pct}% YoY`}
        />
        <KpiCard title="Gross Advances" value={`${fmtINR(k.gross_advances_cr)} Cr`} subtitle={`PCR Proxy: ${k.provision_coverage_proxy_pct}%`} accent="#818CF8" />
        <KpiCard title="SCB NPA Recovery (FY24-25)" value={`${fmtINR(k.scb_recovery_fy2425_cr)} Cr`} subtitle="RBI Table IV.9 Gross NPA Reductions" accent="#22C55E" />
        <KpiCard title="SCB Write-Offs (FY24-25)" value={`${fmtINR(k.scb_writeoffs_fy2425_cr)} Cr`} subtitle="RBI Table IV.9 Gross NPA Reductions" accent="#F59E0B" />
        <KpiCard
          title="Data Quality & Integrity"
          value={k.checksums_verified ? '12 / 12 SHA-256 OK' : 'CHECK REQUIRED'}
          subtitle="Strict Official vs Synthetic Isolation"
          accent="#22C55E"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <SectionCard title="Official RBI UPI Monthly Trajectory (Last 18 Months)" subtitle="Value in INR Crore & Volume in Lakh">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.charts.upi_monthly_trend}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="month" stroke="#94A3B8" fontSize={11} />
                <YAxis stroke="#94A3B8" fontSize={11} tickFormatter={(v) => `${(v / 100000).toFixed(0)}L Cr`} />
                <Tooltip {...CHART_TOOLTIP} />
                <Area type="monotone" dataKey="value_inr_crore" name="UPI Value (INR Cr)" stroke="#14B8A6" fill="#14B8A6" fillOpacity={0.18} strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>

        <SectionCard title={`Asset Quality Trajectory — ${data.selected_bank_group}`} subtitle="Gross NPA % vs Net NPA % (RBI Table 50)">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.charts.npa_trend}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="financial_year" stroke="#94A3B8" fontSize={11} />
                <YAxis stroke="#94A3B8" fontSize={11} unit="%" />
                <Tooltip {...CHART_TOOLTIP} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Line type="monotone" dataKey="gross_npa_pct_gross_advances" name="Gross NPA %" stroke="#F59E0B" strokeWidth={2.2} dot={{ r: 3 }} />
                <Line type="monotone" dataKey="net_npa_pct_net_advances" name="Net NPA %" stroke="#38BDF8" strokeWidth={2.2} dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>

        <SectionCard title="Annual Reported Banking Fraud (INR Crore, Full FYs)" subtitle="RBI Reported Frauds >= INR 1 Lakh (Amount Involved ≠ Net Loss)">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.charts.fraud_history}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="financial_year" stroke="#94A3B8" fontSize={11} />
                <YAxis stroke="#94A3B8" fontSize={11} />
                <Tooltip {...CHART_TOOLTIP} />
                <Bar dataKey="amount_involved_inr_crore" name="Amount Involved (INR Cr)" fill="#818CF8" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>

        <SectionCard title="Top 8 Banks by Cumulative Reported Fraud Amount" subtitle="Rajya Sabha Q18 (FY 2022-23 to FY 2024-25)">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.charts.top_banks_fraud} layout="vertical" margin={{ left: 30 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis type="number" stroke="#94A3B8" fontSize={11} />
                <YAxis dataKey="bank_name_as_reported" type="category" width={135} stroke="#94A3B8" fontSize={10} />
                <Tooltip {...CHART_TOOLTIP} />
                <Bar dataKey="total_amount_crore" name="Amount Involved (INR Cr)" fill="#38BDF8" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>
      </div>

      <SectionCard title="Automated Executive Analytical Insights" subtitle="Computed dynamically from verified official RBI & Parliament tables">
        <ul className="space-y-2 text-xs text-slate-600 dark:text-slate-300">
          {data.insights.map((ins: string, idx: number) => (
            <li key={idx} className="flex items-start gap-2">
              <ShieldCheck className="w-4 h-4 text-[#14B8A6] shrink-0 mt-0.5" />
              <span>{ins}</span>
            </li>
          ))}
        </ul>
      </SectionCard>
    </div>
  );
};

/* ==================== 2. INDIAN BANKING INTELLIGENCE ==================== */
export const BankingIntelligencePage: React.FC = () => {
  const [fy, setFy] = useState('ALL');
  const [annex, setAnnex] = useState('ALL');
  const [search, setSearch] = useState('');
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiGet(`/api/banking/fraud?fy=${fy}&annex=${annex}&search=${encodeURIComponent(search)}`).then(setData);
  }, [fy, annex, search]);

  if (!data) return <LoadingState />;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <DataBadge type="official" />
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="w-3.5 h-3.5 absolute left-2.5 top-2.5 text-slate-400" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search 65 banks..."
              className="pl-8 pr-3 py-1.5 text-xs rounded-lg bg-white dark:bg-[#111F33] border border-slate-300 dark:border-slate-700"
            />
          </div>
          <select value={fy} onChange={(e) => setFy(e.target.value)} className="bg-white dark:bg-[#111F33] border border-slate-300 dark:border-slate-700 rounded-lg px-2.5 py-1.5 text-xs">
            <option value="ALL">All FYs (22-23 to 24-25)</option>
            <option value="2024-25">FY 2024-25</option>
            <option value="2023-24">FY 2023-24</option>
            <option value="2022-23">FY 2022-23</option>
          </select>
          <select value={annex} onChange={(e) => setAnnex(e.target.value)} className="bg-white dark:bg-[#111F33] border border-slate-300 dark:border-slate-700 rounded-lg px-2.5 py-1.5 text-xs">
            <option value="ALL">All Annexes</option>
            <option value="Annex-1">Annex-1 (PSBs)</option>
            <option value="Annex-2">Annex-2 (Private/Foreign/SFB/Payments)</option>
          </select>
          <a href="/api/exports/bank_fraud" className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#38BDF8]/15 text-[#38BDF8] border border-[#38BDF8]/30 text-xs font-medium">
            <Download className="w-3.5 h-3.5" /> CSV
          </a>
        </div>
      </div>

      <NoticeBanner variant="info" text={data.note} />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <SectionCard title="Top Reported Banks by Amount Involved (INR Cr)" subtitle="Filtered by FY & Annex selection">
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.bank_summary_top20.slice(0, 12)} layout="vertical" margin={{ left: 30 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis type="number" stroke="#94A3B8" fontSize={11} />
                <YAxis dataKey="bank_name_as_reported" type="category" width={145} stroke="#94A3B8" fontSize={10} />
                <Tooltip {...CHART_TOOLTIP} />
                <Bar dataKey="total_amount_crore" name="Amount Involved (INR Cr)" fill="#38BDF8" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>

        <SectionCard title="21-Year Cumulative Fraud by Banking Operation" subtitle="Full FYs 2004-05 to 2024-25 (Excluding Total Row)">
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.operation_summary.slice(0, 10)} layout="vertical" margin={{ left: 25 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis type="number" stroke="#94A3B8" fontSize={11} />
                <YAxis dataKey="operation" type="category" width={130} stroke="#94A3B8" fontSize={10} />
                <Tooltip {...CHART_TOOLTIP} />
                <Bar dataKey="total_amount_crore" name="Cumulative Amount (INR Cr)" fill="#818CF8" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>
      </div>

      <SectionCard title="Bank-wise Reported Fraud Ledger (Rajya Sabha Q18 — 22 Jul 2025)" subtitle={`Showing ${data.bank_records.length} records (blank dashes preserved as null)`}>
        <div className="overflow-x-auto max-h-96">
          <table className="w-full text-xs text-left">
            <thead className="text-[11px] uppercase text-slate-400 border-b border-slate-800 sticky top-0 bg-white dark:bg-[#111F33]">
              <tr>
                <th className="py-2 px-3">Bank Name (As Reported)</th>
                <th className="py-2 px-3">Source Annex</th>
                <th className="py-2 px-3">Financial Year</th>
                <th className="py-2 px-3 text-right">Fraud Cases</th>
                <th className="py-2 px-3 text-right">Amount Involved (INR Cr)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 tabular-nums">
              {data.bank_records.slice(0, 60).map((r: any, i: number) => (
                <tr key={i} className="hover:bg-slate-800/30">
                  <td className="py-2 px-3 font-medium">{r.bank_name_as_reported}</td>
                  <td className="py-2 px-3 text-slate-400">{r.source_annex}</td>
                  <td className="py-2 px-3">{r.financial_year}</td>
                  <td className="py-2 px-3 text-right">{r.fraud_count != null ? fmtNum(r.fraud_count) : '—'}</td>
                  <td className="py-2 px-3 text-right font-semibold text-[#38BDF8]">{r.amount_involved_inr_crore != null ? fmtINR(r.amount_involved_inr_crore, 2) : '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
    </div>
  );
};

/* ==================== 3. DIGITAL PAYMENTS (OFFICIAL + SEPARATE SYNTHETIC) ==================== */
export const DigitalPaymentsPage: React.FC = () => {
  const [channel, setChannel] = useState('UPI');
  const [tab, setTab] = useState<'official' | 'synthetic'>('official');
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiGet(`/api/payments/digital?channel=${encodeURIComponent(channel)}`).then(setData);
  }, [channel]);

  if (!data) return <LoadingState />;

  const channels = ['UPI', 'NEFT', 'IMPS', 'RTGS', 'Credit Cards', 'Debit Cards', 'Prepaid Payment Instruments', 'Total Digital Payments'];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <button
            onClick={() => setTab('official')}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold border ${tab === 'official' ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40' : 'border-slate-700 text-slate-400'}`}
          >
            Official RBI Payment Systems
          </button>
          <button
            onClick={() => setTab('synthetic')}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold border ${tab === 'synthetic' ? 'bg-amber-500/20 text-amber-300 border-amber-500/40' : 'border-slate-700 text-slate-400'}`}
          >
            Synthetic UPI 2024 Behaviour (250K)
          </button>
        </div>
        {tab === 'official' && (
          <div className="flex items-center gap-2">
            <select value={channel} onChange={(e) => setChannel(e.target.value)} className="bg-white dark:bg-[#111F33] border border-slate-300 dark:border-slate-700 rounded-lg px-3 py-1.5 text-xs">
              {channels.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
            <a href="/api/exports/digital_payments" className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#38BDF8]/15 text-[#38BDF8] border border-[#38BDF8]/30 text-xs font-medium">
              <Download className="w-3.5 h-3.5" /> CSV
            </a>
          </div>
        )}
      </div>

      {tab === 'official' ? (
        <div className="space-y-5">
          <DataBadge type="official" />
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <SectionCard title={`Monthly ${channel} Value (INR Crore)`} subtitle="RBI Payment System Indicators (Latest Vintage per Month)">
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={data.official.monthly}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis dataKey="month" stroke="#94A3B8" fontSize={11} />
                    <YAxis stroke="#94A3B8" fontSize={11} />
                    <Tooltip {...CHART_TOOLTIP} />
                    <Area type="monotone" dataKey="value_inr_crore" name="Value (INR Cr)" stroke="#38BDF8" fill="#38BDF8" fillOpacity={0.2} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </SectionCard>

            <SectionCard title="Official RBI CPFIR Domestic Payment Fraud (Monthly)" subtitle="System-wide domestic payments (not UPI-only; July 2024 reporting regime update)">
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.official.cpfir_domestic_fraud_monthly}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis dataKey="month" stroke="#94A3B8" fontSize={11} />
                    <YAxis stroke="#94A3B8" fontSize={11} />
                    <Tooltip {...CHART_TOOLTIP} />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                    <Line type="monotone" dataKey="fraud_value_inr_crore" name="Fraud Value (INR Cr)" stroke="#EF4444" strokeWidth={2} dot={false} />
                    <Line type="monotone" dataKey="fraud_to_payment_value_bps" name="Fraud-to-Value (bps)" stroke="#F59E0B" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </SectionCard>
          </div>

          <SectionCard title="Latest Month Official Channel Mix (Excluding Overlapping Aggregate Total)" subtitle="ATV (INR) = (Value in Cr / Volume in Lakh) x 100">
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left tabular-nums">
                <thead className="text-[11px] uppercase text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="py-2 px-3">Payment System</th>
                    <th className="py-2 px-3">Month</th>
                    <th className="py-2 px-3 text-right">Volume (Lakh)</th>
                    <th className="py-2 px-3 text-right">Value (INR Cr)</th>
                    <th className="py-2 px-3 text-right">Avg Txn Value (INR)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {data.official.latest_channel_mix.map((r: any, i: number) => (
                    <tr key={i} className="hover:bg-slate-800/30">
                      <td className="py-2 px-3 font-medium">{r.payment_system}</td>
                      <td className="py-2 px-3 text-slate-400">{r.month}</td>
                      <td className="py-2 px-3 text-right">{fmtNum(r.volume_lakh, 2)}</td>
                      <td className="py-2 px-3 text-right font-semibold text-[#14B8A6]">{fmtINR(r.value_inr_crore)}</td>
                      <td className="py-2 px-3 text-right">{fmtINR(r.avg_txn_value_inr, 2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </SectionCard>
        </div>
      ) : (
        <div className="space-y-5">
          <DataBadge type="synthetic" />
          <NoticeBanner variant="warning" text={data.synthetic_upi_2024.disclaimer} />
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <SectionCard title="Synthetic UPI 2024: Hourly Transaction Volume" subtitle="250,000 simulated transactions">
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.synthetic_upi_2024.by_hour}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis dataKey="hour_of_day" stroke="#94A3B8" fontSize={11} />
                    <YAxis stroke="#94A3B8" fontSize={11} />
                    <Tooltip {...CHART_TOOLTIP} />
                    <Bar dataKey="txns" name="Transactions" fill="#F59E0B" radius={[3, 3, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </SectionCard>

            <SectionCard title="Synthetic UPI 2024: Merchant Category Value (INR Cr)" subtitle="Simulated P2P & P2M category breakdown">
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.synthetic_upi_2024.by_merchant_category} layout="vertical" margin={{ left: 20 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis type="number" stroke="#94A3B8" fontSize={11} />
                    <YAxis dataKey="merchant_category" type="category" width={110} stroke="#94A3B8" fontSize={10} />
                    <Tooltip {...CHART_TOOLTIP} />
                    <Bar dataKey="value_crore" name="Value (INR Cr)" fill="#14B8A6" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </SectionCard>
          </div>
          <SectionCard title="Synthetic UPI 2024: P2P vs P2M vs Recharge vs Bill Payment">
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left tabular-nums">
                <thead className="text-[11px] uppercase text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="py-2 px-3">Type</th>
                    <th className="py-2 px-3 text-right">Transactions</th>
                    <th className="py-2 px-3 text-right">Value (Cr)</th>
                    <th className="py-2 px-3 text-right">Avg INR</th>
                    <th className="py-2 px-3 text-right">Success %</th>
                    <th className="py-2 px-3 text-right">Sim. Fraud Rate %</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {data.synthetic_upi_2024.by_transaction_type.map((r: any, i: number) => (
                    <tr key={i}>
                      <td className="py-2 px-3 font-semibold">{r.transaction_type}</td>
                      <td className="py-2 px-3 text-right">{fmtNum(r.txns)}</td>
                      <td className="py-2 px-3 text-right">{fmtINR(r.value_crore, 2)}</td>
                      <td className="py-2 px-3 text-right">{fmtINR(r.avg_inr, 2)}</td>
                      <td className="py-2 px-3 text-right text-emerald-400">{r.success_rate_pct}%</td>
                      <td className="py-2 px-3 text-right text-amber-400">{r.synthetic_fraud_rate_pct}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </SectionCard>
        </div>
      )}
    </div>
  );
};

/* ==================== 4. GEOSPATIAL ANALYTICS (SYNTHETIC INDIA + MAHARASHTRA) ==================== */
export const GeospatialPage: React.FC = () => {
  const [dataset, setDataset] = useState<'upi_transactions_2024' | 'indian_banking_transactions'>('upi_transactions_2024');
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiGet(`/api/geospatial/states?dataset=${dataset}`).then(setData);
  }, [dataset]);

  if (!data) return <LoadingState />;

  const maxVal = Math.max(...data.states.map((s: any) => s.total_value_crore || 1));

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <DataBadge type="synthetic" label="SYNTHETIC GEOSPATIAL SIMULATION — NOT OFFICIAL CRIME MAP" />
        <select
          value={dataset}
          onChange={(e) => setDataset(e.target.value as any)}
          className="bg-white dark:bg-[#111F33] border border-slate-300 dark:border-slate-700 rounded-lg px-3 py-1.5 text-xs"
        >
          <option value="upi_transactions_2024">Synthetic UPI 2024 (250K)</option>
          <option value="indian_banking_transactions">Synthetic Banking 2019-2024 (550K)</option>
        </select>
      </div>
      <NoticeBanner variant="warning" text={data.disclaimer} />

      <SectionCard title="India State-Wise Simulated Transaction Heatmap Grid" subtitle="Color intensity scaled by total simulated transaction value (INR Crore); state-level only">
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-3">
          {data.states.map((s: any) => {
            const intensity = Math.max(0.18, (s.total_value_crore || 0) / maxVal);
            return (
              <div
                key={s.state}
                className="rounded-lg p-3 border border-slate-700/70 transition-transform hover:scale-[1.02]"
                style={{ backgroundColor: `rgba(56, 189, 248, ${(intensity * 0.28).toFixed(2)})` }}
              >
                <div className="flex items-center justify-between gap-1">
                  <span className="text-xs font-semibold truncate">{s.state}</span>
                  <MapPin className="w-3.5 h-3.5 text-[#38BDF8] shrink-0" />
                </div>
                <div className="text-base font-bold tabular-nums mt-1">{fmtINR(s.total_value_crore, 1)} Cr</div>
                <div className="text-[11px] text-slate-300 tabular-nums mt-0.5">
                  {fmtNum(s.txn_count)} txns • Fraud: <span className="text-amber-300">{s.synthetic_fraud_rate_pct}%</span>
                </div>
              </div>
            );
          })}
        </div>
      </SectionCard>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <SectionCard title="Maharashtra Specific Drill-Down (Synthetic)" subtitle="Breakdown by available category/channel in Maharashtra">
          <div className="overflow-x-auto max-h-72">
            <table className="w-full text-xs text-left tabular-nums">
              <thead className="text-[11px] uppercase text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-2 px-3">{dataset === 'upi_transactions_2024' ? 'Merchant Category' : 'Channel'}</th>
                  <th className="py-2 px-3">Type</th>
                  <th className="py-2 px-3 text-right">Txns</th>
                  <th className="py-2 px-3 text-right">Value (Cr)</th>
                  <th className="py-2 px-3 text-right">Sim. Fraud %</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {data.maharashtra_drilldown.slice(0, 15).map((r: any, i: number) => (
                  <tr key={i}>
                    <td className="py-2 px-3 font-medium">{r.category || r.channel}</td>
                    <td className="py-2 px-3 text-slate-400">{r.transaction_type}</td>
                    <td className="py-2 px-3 text-right">{fmtNum(r.txn_count)}</td>
                    <td className="py-2 px-3 text-right">{fmtINR(r.total_value_crore, 2)}</td>
                    <td className="py-2 px-3 text-right text-amber-400">{r.synthetic_fraud_rate_pct}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </SectionCard>

        <SectionCard title="Top States by Simulated Fraud Rate (%)" subtitle="Synthetic dataset labels only">
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={[...data.states].sort((a, b) => b.synthetic_fraud_rate_pct - a.synthetic_fraud_rate_pct).slice(0, 10)} layout="vertical" margin={{ left: 25 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis type="number" stroke="#94A3B8" fontSize={11} unit="%" />
                <YAxis dataKey="state" type="category" width={110} stroke="#94A3B8" fontSize={10} />
                <Tooltip {...CHART_TOOLTIP} />
                <Bar dataKey="synthetic_fraud_rate_pct" name="Sim. Fraud Rate %" fill="#F59E0B" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>
      </div>
    </div>
  );
};

/* ==================== 5. CREDIT RISK & NPA + HYPOTHETICAL EL SIMULATOR ==================== */
export const CreditRiskNpaPage: React.FC = () => {
  const [bankGroup, setBankGroup] = useState('Scheduled Commercial Banks');
  const [data, setData] = useState<any>(null);
  const [pdPct, setPdPct] = useState(2.5);
  const [lgdPct, setLgdPct] = useState(45.0);
  const [eadCr, setEadCr] = useState(10000);
  const [elRes, setElRes] = useState<any>(null);

  useEffect(() => {
    apiGet(`/api/credit-risk/npa?bank_group=${encodeURIComponent(bankGroup)}`).then(setData);
  }, [bankGroup]);

  const runEl = () => {
    apiPost('/api/credit-risk/expected-loss', { pd_pct: pdPct, lgd_pct: lgdPct, ead_inr_crore: eadCr }).then(setElRes);
  };

  useEffect(() => {
    runEl();
  }, []);

  if (!data) return <LoadingState />;

  const scbMov = data.fy2425_movement.filter((m: any) => m.bank_group === 'SCBs');

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <DataBadge type="official" />
        <div className="flex items-center gap-2">
          <select value={bankGroup} onChange={(e) => setBankGroup(e.target.value)} className="bg-white dark:bg-[#111F33] border border-slate-300 dark:border-slate-700 rounded-lg px-3 py-1.5 text-xs">
            {data.available_bank_groups.map((bg: string) => (
              <option key={bg} value={bg}>{bg}</option>
            ))}
          </select>
          <a href="/api/exports/npa_trends" className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#38BDF8]/15 text-[#38BDF8] border border-[#38BDF8]/30 text-xs font-medium">
            <Download className="w-3.5 h-3.5" /> CSV
          </a>
        </div>
      </div>

      <NoticeBanner variant="info" text={data.disclaimer} />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <SectionCard title={`Gross vs Net NPA Ratios — ${bankGroup}`} subtitle="FY 2013-14 to FY 2024-25 (Provisional)">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.selected_trend}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="financial_year" stroke="#94A3B8" fontSize={11} />
                <YAxis stroke="#94A3B8" fontSize={11} unit="%" />
                <Tooltip {...CHART_TOOLTIP} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Line type="monotone" dataKey="gross_npa_pct_gross_advances" name="Gross NPA %" stroke="#EF4444" strokeWidth={2.2} />
                <Line type="monotone" dataKey="net_npa_pct_net_advances" name="Net NPA %" stroke="#38BDF8" strokeWidth={2.2} />
                <Line type="monotone" dataKey="provision_coverage_proxy_pct" name="PCR Proxy %" stroke="#22C55E" strokeWidth={2} strokeDasharray="4 4" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>

        <SectionCard title="SCBs Gross NPA Movement (FY 2024-25, INR Cr)" subtitle="RBI Table IV.9: Opening, Additions, Recoveries, Upgradations, Write-offs, Closing">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={scbMov} layout="vertical" margin={{ left: 30 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis type="number" stroke="#94A3B8" fontSize={11} />
                <YAxis dataKey="metric" type="category" width={155} stroke="#94A3B8" fontSize={10} />
                <Tooltip {...CHART_TOOLTIP} />
                <Bar dataKey="value" name="INR Crore" radius={[0, 4, 4, 0]}>
                  {scbMov.map((entry: any, idx: number) => (
                    <Cell key={idx} fill={entry.metric.includes('Addition') ? '#EF4444' : entry.metric.includes('Recovered') || entry.metric.includes('Upgrad') ? '#22C55E' : '#38BDF8'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>
      </div>

      <SectionCard
        title="Educational Expected Loss Scenario Simulator (EL = PD × LGD × EAD)"
        subtitle="Hypothetical user-supplied portfolio assumptions — NOT an individual credit decision or loan approval tool"
        right={<DataBadge type="hypothetical" />}
      >
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
          <div>
            <label className="block text-xs text-slate-400 mb-1">Hypothetical PD (%)</label>
            <input type="number" step="0.1" value={pdPct} onChange={(e) => setPdPct(Number(e.target.value))} className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm tabular-nums" />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Hypothetical LGD (%)</label>
            <input type="number" step="1" value={lgdPct} onChange={(e) => setLgdPct(Number(e.target.value))} className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm tabular-nums" />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Hypothetical EAD (INR Cr)</label>
            <input type="number" step="500" value={eadCr} onChange={(e) => setEadCr(Number(e.target.value))} className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm tabular-nums" />
          </div>
          <button onClick={runEl} className="inline-flex items-center justify-center gap-2 px-4 py-2 rounded-lg bg-[#38BDF8] text-slate-950 font-semibold text-xs hover:bg-sky-300">
            <Calculator className="w-4 h-4" /> Compute Stress Scenarios
          </button>
        </div>

        {elRes && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-4">
            {elRes.stress_scenarios.map((sc: any) => (
              <div key={sc.scenario} className="p-3.5 rounded-lg bg-slate-900/70 border border-slate-800">
                <div className="text-xs font-medium text-slate-400">{sc.scenario}</div>
                <div className="text-xl font-bold text-[#38BDF8] tabular-nums mt-1">{fmtINR(sc.el_inr_crore, 2)} Cr</div>
                <div className="text-[11px] text-slate-400 mt-0.5">PD {sc.pd_pct}% × LGD {sc.lgd_pct}%</div>
              </div>
            ))}
          </div>
        )}
      </SectionCard>
    </div>
  );
};
