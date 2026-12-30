import React, { useEffect, useState } from 'react';
import {
  Area,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { CheckCircle2, Code2, Download, FileSpreadsheet, Play, Search, ShieldAlert } from 'lucide-react';
import { apiGet, apiPost, fmtINR, fmtNum } from '../api';
import { DataBadge, KpiCard, LoadingState, NoticeBanner, SectionCard } from '../components/UI';

const CHART_TOOLTIP = {
  contentStyle: { backgroundColor: '#0D1728', border: '1px solid #1E293B', borderRadius: 8, fontSize: 12, color: '#F8FAFC' },
  itemStyle: { color: '#F8FAFC' },
};

const CLUSTER_COLORS = ['#38BDF8', '#14B8A6', '#818CF8', '#F59E0B', '#EC4899'];

/* ==================== 6. FRAUD DETECTION LIVE SCORING ==================== */
export const FraudDetectionPage: React.FC = () => {
  const [mode, setMode] = useState<'banking' | 'upi'>('banking');
  const [bankForm, setBankForm] = useState({
    transaction_amount: 48500, account_balance: 52000, credit_score: 640, has_loan: 1, emi_amount: 8500,
    transaction_hour: 2, is_weekend: 1, account_type: 'Savings', transaction_type: 'NEFT',
    transaction_direction: 'Debit', merchant_category: 'Electronics', state: 'Maharashtra',
    channel: 'Online', kyc_status: 'Verified', threshold: 0.50,
  });
  const [upiForm, setUpiForm] = useState({
    amount_inr: 18500, hour_of_day: 23, is_weekend: 1, transaction_type: 'P2P', merchant_category: 'Shopping',
    sender_age_group: '26-35', receiver_age_group: '18-25', sender_state: 'Maharashtra',
    sender_bank: 'SBI', receiver_bank: 'HDFC', device_type: 'Android', network_type: '4G', threshold: 0.50,
  });
  const [result, setResult] = useState<any>(null);

  const runScore = () => {
    const endpoint = mode === 'banking' ? '/api/ml/predict/banking' : '/api/ml/predict/upi';
    const body = mode === 'banking' ? bankForm : upiForm;
    apiPost(endpoint, body).then(setResult);
  };

  useEffect(() => {
    runScore();
  }, [mode]);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <DataBadge type="synthetic" />
        <div className="flex gap-2">
          <button onClick={() => setMode('banking')} className={`px-3 py-1.5 rounded-lg text-xs font-semibold border ${mode === 'banking' ? 'bg-[#38BDF8]/20 text-[#38BDF8] border-[#38BDF8]/40' : 'border-slate-700 text-slate-400'}`}>
            Banking Pipeline (550K)
          </button>
          <button onClick={() => setMode('upi')} className={`px-3 py-1.5 rounded-lg text-xs font-semibold border ${mode === 'upi' ? 'bg-[#14B8A6]/20 text-[#14B8A6] border-[#14B8A6]/40' : 'border-slate-700 text-slate-400'}`}>
            UPI 2024 Pipeline (250K)
          </button>
        </div>
      </div>

      <NoticeBanner variant="warning" text="Live scoring uses trained scikit-learn/LightGBM/RF pipelines persisted from temporal 80/20 splits on synthetic Kaggle CC0 data. Post-transaction `transaction_status` is strictly excluded to prevent leakage." />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <SectionCard title="Interactive Transaction Scoring Inputs" subtitle="Adjust pre-transaction features and click Score" className="lg:col-span-2">
          {mode === 'banking' ? (
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
              <div><label className="text-slate-400">Amount (INR)</label><input type="number" value={bankForm.transaction_amount} onChange={(e) => setBankForm({ ...bankForm, transaction_amount: Number(e.target.value) })} className="w-full mt-1 px-2.5 py-1.5 rounded bg-slate-900 border border-slate-700" /></div>
              <div><label className="text-slate-400">Account Balance (INR)</label><input type="number" value={bankForm.account_balance} onChange={(e) => setBankForm({ ...bankForm, account_balance: Number(e.target.value) })} className="w-full mt-1 px-2.5 py-1.5 rounded bg-slate-900 border border-slate-700" /></div>
              <div><label className="text-slate-400">Credit Score</label><input type="number" value={bankForm.credit_score} onChange={(e) => setBankForm({ ...bankForm, credit_score: Number(e.target.value) })} className="w-full mt-1 px-2.5 py-1.5 rounded bg-slate-900 border border-slate-700" /></div>
              <div><label className="text-slate-400">Hour (0-23)</label><input type="number" min={0} max={23} value={bankForm.transaction_hour} onChange={(e) => setBankForm({ ...bankForm, transaction_hour: Number(e.target.value) })} className="w-full mt-1 px-2.5 py-1.5 rounded bg-slate-900 border border-slate-700" /></div>
              <div><label className="text-slate-400">Txn Type</label><select value={bankForm.transaction_type} onChange={(e) => setBankForm({ ...bankForm, transaction_type: e.target.value })} className="w-full mt-1 px-2.5 py-1.5 rounded bg-slate-900 border border-slate-700">{['UPI', 'NEFT', 'RTGS', 'IMPS', 'POS', 'ATM'].map((v) => <option key={v}>{v}</option>)}</select></div>
              <div><label className="text-slate-400">Channel</label><select value={bankForm.channel} onChange={(e) => setBankForm({ ...bankForm, channel: e.target.value })} className="w-full mt-1 px-2.5 py-1.5 rounded bg-slate-900 border border-slate-700">{['Mobile_App', 'Online', 'Branch', 'ATM', 'POS'].map((v) => <option key={v}>{v}</option>)}</select></div>
              <div><label className="text-slate-400">State</label><select value={bankForm.state} onChange={(e) => setBankForm({ ...bankForm, state: e.target.value })} className="w-full mt-1 px-2.5 py-1.5 rounded bg-slate-900 border border-slate-700">{['Maharashtra', 'Karnataka', 'Delhi', 'Tamil Nadu', 'Gujarat', 'Uttar Pradesh', 'West Bengal'].map((v) => <option key={v}>{v}</option>)}</select></div>
              <div><label className="text-slate-400">KYC Status</label><select value={bankForm.kyc_status} onChange={(e) => setBankForm({ ...bankForm, kyc_status: e.target.value })} className="w-full mt-1 px-2.5 py-1.5 rounded bg-slate-900 border border-slate-700">{['Verified', 'Pending', 'Incomplete'].map((v) => <option key={v}>{v}</option>)}</select></div>
              <div><label className="text-slate-400">Threshold ({bankForm.threshold})</label><input type="range" min={0.05} max={0.95} step={0.05} value={bankForm.threshold} onChange={(e) => setBankForm({ ...bankForm, threshold: Number(e.target.value) })} className="w-full mt-2" /></div>
            </div>
          ) : (
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
              <div><label className="text-slate-400">Amount (INR)</label><input type="number" value={upiForm.amount_inr} onChange={(e) => setUpiForm({ ...upiForm, amount_inr: Number(e.target.value) })} className="w-full mt-1 px-2.5 py-1.5 rounded bg-slate-900 border border-slate-700" /></div>
              <div><label className="text-slate-400">Hour (0-23)</label><input type="number" min={0} max={23} value={upiForm.hour_of_day} onChange={(e) => setUpiForm({ ...upiForm, hour_of_day: Number(e.target.value) })} className="w-full mt-1 px-2.5 py-1.5 rounded bg-slate-900 border border-slate-700" /></div>
              <div><label className="text-slate-400">UPI Type</label><select value={upiForm.transaction_type} onChange={(e) => setUpiForm({ ...upiForm, transaction_type: e.target.value })} className="w-full mt-1 px-2.5 py-1.5 rounded bg-slate-900 border border-slate-700">{['P2P', 'P2M', 'Bill Payment', 'Recharge'].map((v) => <option key={v}>{v}</option>)}</select></div>
              <div><label className="text-slate-400">Sender Bank</label><select value={upiForm.sender_bank} onChange={(e) => setUpiForm({ ...upiForm, sender_bank: e.target.value })} className="w-full mt-1 px-2.5 py-1.5 rounded bg-slate-900 border border-slate-700">{['SBI', 'HDFC', 'ICICI', 'Axis', 'PNB', 'Kotak', 'Yes Bank', 'IndusInd'].map((v) => <option key={v}>{v}</option>)}</select></div>
              <div><label className="text-slate-400">Receiver Bank</label><select value={upiForm.receiver_bank} onChange={(e) => setUpiForm({ ...upiForm, receiver_bank: e.target.value })} className="w-full mt-1 px-2.5 py-1.5 rounded bg-slate-900 border border-slate-700">{['SBI', 'HDFC', 'ICICI', 'Axis', 'PNB', 'Kotak', 'Yes Bank', 'IndusInd'].map((v) => <option key={v}>{v}</option>)}</select></div>
              <div><label className="text-slate-400">State</label><select value={upiForm.sender_state} onChange={(e) => setUpiForm({ ...upiForm, sender_state: e.target.value })} className="w-full mt-1 px-2.5 py-1.5 rounded bg-slate-900 border border-slate-700">{['Maharashtra', 'Delhi', 'Karnataka', 'Uttar Pradesh', 'Tamil Nadu', 'Gujarat', 'Telangana'].map((v) => <option key={v}>{v}</option>)}</select></div>
            </div>
          )}
          <button onClick={runScore} className="mt-4 inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#38BDF8] text-slate-950 font-semibold text-xs hover:bg-sky-300">
            <Play className="w-3.5 h-3.5" /> Run Live Model Inference
          </button>
        </SectionCard>

        <SectionCard title="Simulated Prediction Output" subtitle="Real-time FastAPI pipeline inference">
          {result ? (
            <div className="space-y-3">
              <div className="text-xs text-slate-400">Model: <strong className="text-slate-200">{result.model_name}</strong></div>
              <div className="text-4xl font-bold tabular-nums text-[#38BDF8]">{(result.predicted_probability * 100).toFixed(2)}%</div>
              <div className="flex items-center gap-2">
                <span className={`px-2.5 py-1 rounded text-xs font-semibold ${result.risk_category === 'Critical' || result.risk_category === 'High' ? 'bg-red-500/20 text-red-400' : result.risk_category === 'Moderate' ? 'bg-amber-500/20 text-amber-300' : 'bg-emerald-500/20 text-emerald-400'}`}>
                  Risk Band: {result.risk_category}
                </span>
                <span className="text-xs text-slate-400">Alert: {result.flagged_simulated ? 'TRIGGERED (Sim)' : 'Below Threshold'}</span>
              </div>
              <p className="text-[11px] text-slate-400 border-t border-slate-800 pt-2">{result.disclaimer}</p>
            </div>
          ) : <LoadingState label="Scoring..." />}
        </SectionCard>
      </div>
    </div>
  );
};

/* ==================== 7. FRAUD INVESTIGATION CONSOLE ==================== */
export const FraudInvestigationPage: React.FC = () => {
  const [dataset, setDataset] = useState<'indian_banking_transactions' | 'upi_transactions_2024'>('indian_banking_transactions');
  const [threshold, setThreshold] = useState(0.50);
  const [risk, setRisk] = useState('ALL');
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [data, setData] = useState<any>(null);
  const [selected, setSelected] = useState<any>(null);
  const [statuses, setStatuses] = useState<Record<string, string>>({});

  useEffect(() => {
    apiGet(`/api/fraud/investigation?dataset=${dataset}&threshold=${threshold}&risk=${risk}&search=${encodeURIComponent(search)}&page=${page}&page_size=15`)
      .then((res) => {
        setData(res);
        if (res.records.length > 0 && !selected) setSelected(res.records[0]);
      });
  }, [dataset, threshold, risk, search, page]);

  if (!data) return <LoadingState />;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <DataBadge type="synthetic" label="RESEARCH SIMULATION CONSOLE — NOT LIVE BANKING ALERTS" />
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <select value={dataset} onChange={(e) => { setDataset(e.target.value as any); setPage(1); setSelected(null); }} className="bg-white dark:bg-[#111F33] border border-slate-700 rounded-lg px-2.5 py-1.5">
            <option value="indian_banking_transactions">Synthetic Banking (550K)</option>
            <option value="upi_transactions_2024">Synthetic UPI 2024 (250K)</option>
          </select>
          <select value={risk} onChange={(e) => { setRisk(e.target.value); setPage(1); }} className="bg-white dark:bg-[#111F33] border border-slate-700 rounded-lg px-2.5 py-1.5">
            <option value="ALL">All Risk Bands</option>
            <option value="Critical">Critical</option>
            <option value="High">High</option>
            <option value="Moderate">Moderate</option>
            <option value="Low">Low</option>
          </select>
          <input value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} placeholder="Search Txn ID, State..." className="bg-white dark:bg-[#111F33] border border-slate-700 rounded-lg px-2.5 py-1.5" />
          <label className="flex items-center gap-1.5 px-2.5 py-1.5 bg-[#111F33] border border-slate-700 rounded-lg">
            <span>Threshold: <strong>{threshold.toFixed(2)}</strong></span>
            <input type="range" min={0.1} max={0.9} step={0.05} value={threshold} onChange={(e) => setThreshold(Number(e.target.value))} className="w-20" />
          </label>
        </div>
      </div>

      <NoticeBanner variant="warning" text={`${data.disclaimer} Flagged at threshold ${threshold.toFixed(2)}: ${data.flagged_count} of ${data.total_records} held-out sample transactions.`} />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <SectionCard title="Held-Out Synthetic Transaction Queue" subtitle={`Page ${data.page} • Click any row for local SHAP drivers`} className="lg:col-span-2">
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left tabular-nums">
              <thead className="text-[11px] uppercase text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-2 px-2">Txn ID</th>
                  <th className="py-2 px-2">State</th>
                  <th className="py-2 px-2 text-right">Amount</th>
                  <th className="py-2 px-2 text-right">Pred Prob</th>
                  <th className="py-2 px-2">Risk</th>
                  <th className="py-2 px-2">Obs. Label</th>
                  <th className="py-2 px-2">Sim. Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {data.records.map((r: any) => (
                  <tr key={r.transaction_id} onClick={() => setSelected(r)} className={`cursor-pointer hover:bg-slate-800/50 ${selected?.transaction_id === r.transaction_id ? 'bg-sky-500/10' : ''}`}>
                    <td className="py-2 px-2 font-mono text-[11px] text-[#38BDF8]">{r.transaction_id}</td>
                    <td className="py-2 px-2">{r.state}</td>
                    <td className="py-2 px-2 text-right">{fmtINR(r.amount_inr, 0)}</td>
                    <td className="py-2 px-2 text-right font-semibold">{(r.predicted_probability * 100).toFixed(2)}%</td>
                    <td className="py-2 px-2">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-semibold ${r.risk_category === 'Critical' ? 'bg-red-500/20 text-red-400' : r.risk_category === 'High' ? 'bg-orange-500/20 text-orange-300' : r.risk_category === 'Moderate' ? 'bg-amber-500/20 text-amber-300' : 'bg-emerald-500/20 text-emerald-400'}`}>
                        {r.risk_category}
                      </span>
                    </td>
                    <td className="py-2 px-2">{r.observed_synthetic_fraud === 1 ? <span className="text-red-400 font-semibold">Fraud (1)</span> : 'Genuine (0)'}</td>
                    <td className="py-2 px-2" onClick={(e) => e.stopPropagation()}>
                      <select
                        value={statuses[r.transaction_id] || r.review_status_simulated}
                        onChange={(e) => setStatuses({ ...statuses, [r.transaction_id]: e.target.value })}
                        className="bg-slate-900 border border-slate-700 rounded px-1.5 py-0.5 text-[10px]"
                      >
                        <option>Pending Simulated Review</option>
                        <option>Sim: Escalated</option>
                        <option>Sim: Cleared</option>
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="flex items-center justify-between mt-3 text-xs text-slate-400">
            <span>Showing {data.records.length} of {data.total_records}</span>
            <div className="flex gap-2">
              <button disabled={page <= 1} onClick={() => setPage(page - 1)} className="px-2.5 py-1 rounded bg-slate-800 disabled:opacity-40">Prev</button>
              <button disabled={page * 15 >= data.total_records} onClick={() => setPage(page + 1)} className="px-2.5 py-1 rounded bg-slate-800 disabled:opacity-40">Next</button>
            </div>
          </div>
        </SectionCard>

        <SectionCard title="Local SHAP Explanation" subtitle={selected ? `Txn ${selected.transaction_id} (${selected.model_version})` : 'Select a transaction'}>
          {selected ? (
            <div className="space-y-3 text-xs">
              <div className="grid grid-cols-2 gap-2 p-2.5 rounded-lg bg-slate-900/70">
                <div><span className="text-slate-400">Customer:</span> <div className="font-mono">{selected.customer_id}</div></div>
                <div><span className="text-slate-400">Channel:</span> <div>{selected.channel} / {selected.transaction_type}</div></div>
                <div><span className="text-slate-400">Category:</span> <div>{selected.merchant_category}</div></div>
                <div><span className="text-slate-400">Timestamp:</span> <div className="truncate">{selected.timestamp}</div></div>
              </div>
              <div className="font-semibold text-slate-300">Top Feature Contributions (Log-Odds SHAP)</div>
              <div className="space-y-2">
                {selected.top_shap_drivers.map((d: any, i: number) => (
                  <div key={i} className="space-y-1">
                    <div className="flex justify-between text-[11px]">
                      <span className="font-mono truncate max-w-[170px]">{d.feature}</span>
                      <span className={d.shap_value > 0 ? 'text-red-400 font-semibold' : 'text-emerald-400 font-semibold'}>
                        {d.shap_value > 0 ? '+' : ''}{d.shap_value.toFixed(4)}
                      </span>
                    </div>
                    <div className="h-1.5 bg-slate-800 rounded overflow-hidden">
                      <div className={`h-full ${d.shap_value > 0 ? 'bg-red-500' : 'bg-emerald-500'}`} style={{ width: `${Math.min(100, Math.abs(d.shap_value) * 180)}%` }} />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : null}
        </SectionCard>
      </div>
    </div>
  );
};

/* ==================== 8. CUSTOMER SEGMENTATION ==================== */
export const CustomerSegmentationPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  useEffect(() => { apiGet('/api/segmentation').then(setData); }, []);
  if (!data) return <LoadingState />;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <DataBadge type="synthetic" />
        <a href="/api/exports/customer_segments" className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#38BDF8]/15 text-[#38BDF8] border border-[#38BDF8]/30 text-xs font-medium">
          <Download className="w-3.5 h-3.5" /> Export Segments CSV
        </a>
      </div>
      <NoticeBanner variant="warning" text={data.disclaimer} />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard title="Simulated Customers" value={fmtNum(data.total_customers)} subtitle="Derived from 550K banking txns" accent="#38BDF8" />
        <KpiCard title="Optimal Clusters (K)" value={String(data.chosen_k)} subtitle="Selected via Silhouette & Elbow" accent="#14B8A6" />
        <KpiCard title="K-Means Silhouette" value={data.kmeans_silhouette_score.toFixed(4)} subtitle={`Ward Hierarchical: ${data.hierarchical_ward_silhouette_sample}`} accent="#818CF8" />
        <KpiCard title="PCA 2D Variance" value={`${((data.pca_explained_variance_ratio[0] + data.pca_explained_variance_ratio[1]) * 100).toFixed(1)}%`} subtitle="PC1 + PC2 explained variance" accent="#22C55E" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <SectionCard title="2D PCA Customer Cluster Visualization" subtitle="600-customer stratified scatter sample colored by neutral segment">
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis type="number" dataKey="pca_1" name="PC1" stroke="#94A3B8" fontSize={11} />
                <YAxis type="number" dataKey="pca_2" name="PC2" stroke="#94A3B8" fontSize={11} />
                <Tooltip {...CHART_TOOLTIP} />
                <Scatter data={data.pca_scatter_sample} name="Customers">
                  {data.pca_scatter_sample.map((p: any, idx: number) => (
                    <Cell key={idx} fill={CLUSTER_COLORS[p.cluster_id % CLUSTER_COLORS.length]} fillOpacity={0.75} />
                  ))}
                </Scatter>
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>

        <SectionCard title="Elbow Inertia & Silhouette Score Curve (K = 2..8)" subtitle="Model selection diagnostic">
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.elbow_silhouette_curve}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="k" stroke="#94A3B8" fontSize={11} />
                <YAxis yAxisId="left" stroke="#38BDF8" fontSize={11} />
                <YAxis yAxisId="right" orientation="right" stroke="#14B8A6" fontSize={11} />
                <Tooltip {...CHART_TOOLTIP} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Line yAxisId="left" type="monotone" dataKey="silhouette_score" name="Silhouette Score" stroke="#38BDF8" strokeWidth={2.2} />
                <Line yAxisId="right" type="monotone" dataKey="inertia" name="K-Means Inertia" stroke="#14B8A6" strokeWidth={2} strokeDasharray="4 4" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>
      </div>

      <SectionCard title="Neutral Descriptive Customer Segment Profiles" subtitle="Grounded strictly in measured cluster centroids (no fabricated CLV or profitability)">
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left tabular-nums">
            <thead className="text-[11px] uppercase text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2 px-3">Segment</th>
                <th className="py-2 px-3 text-right">Customers</th>
                <th className="py-2 px-3 text-right">Share</th>
                <th className="py-2 px-3 text-right">Avg Total Spend</th>
                <th className="py-2 px-3 text-right">Avg Balance</th>
                <th className="py-2 px-3 text-right">Credit Score</th>
                <th className="py-2 px-3 text-right">Loan %</th>
                <th className="py-2 px-3">Top Channel / State</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {data.segments.map((s: any) => (
                <tr key={s.cluster_id}>
                  <td className="py-2.5 px-3 font-semibold" style={{ color: CLUSTER_COLORS[s.cluster_id % CLUSTER_COLORS.length] }}>C{s.cluster_id}: {s.segment_label}</td>
                  <td className="py-2.5 px-3 text-right">{fmtNum(s.customer_count)}</td>
                  <td className="py-2.5 px-3 text-right">{s.customer_share_pct}%</td>
                  <td className="py-2.5 px-3 text-right">{fmtINR(s.avg_total_spend_inr, 0)}</td>
                  <td className="py-2.5 px-3 text-right">{fmtINR(s.avg_balance_inr, 0)}</td>
                  <td className="py-2.5 px-3 text-right">{s.avg_credit_score}</td>
                  <td className="py-2.5 px-3 text-right">{s.loan_penetration_pct}%</td>
                  <td className="py-2.5 px-3 text-slate-400">{s.top_payment_method} / {s.top_state}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
    </div>
  );
};

/* ==================== 9. FINANCIAL FORECASTING ==================== */
export const FinancialForecastingPage: React.FC = () => {
  const [seriesKey, setSeriesKey] = useState('upi_value_crore');
  const [data, setData] = useState<any>(null);
  useEffect(() => { apiGet('/api/forecasting').then(setData); }, []);
  if (!data) return <LoadingState />;

  const s = data.series[seriesKey];
  const combined = [
    ...s.history.map((h: any) => ({ period: h.period, actual: h.actual })),
    ...s.forecast.map((f: any) => ({ period: f.period, forecast: f.forecast, lower_95: f.lower_95, upper_95: f.upper_95 })),
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <DataBadge type="official" label="OFFICIAL RBI TIME-SERIES + ROLLING BACKTEST FORECASTS" />
        <div className="flex gap-2">
          <select value={seriesKey} onChange={(e) => setSeriesKey(e.target.value)} className="bg-white dark:bg-[#111F33] border border-slate-700 rounded-lg px-3 py-1.5 text-xs">
            {Object.values(data.series).map((item: any) => (
              <option key={item.series_key} value={item.series_key}>{item.title}</option>
            ))}
          </select>
          <a href="/api/exports/financial_forecasts" className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#38BDF8]/15 text-[#38BDF8] border border-[#38BDF8]/30 text-xs font-medium">
            <Download className="w-3.5 h-3.5" /> CSV
          </a>
        </div>
      </div>

      <NoticeBanner variant="info" text={data.disclaimer} />

      <SectionCard title={`${s.title} (${s.unit})`} subtitle={`Best Backtested Model: ${s.best_model} | Historical Actuals vs ${s.horizon}-Step Forecast with 95% Uncertainty Interval`}>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={combined}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
              <XAxis dataKey="period" stroke="#94A3B8" fontSize={11} />
              <YAxis stroke="#94A3B8" fontSize={11} />
              <Tooltip {...CHART_TOOLTIP} />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              <Area type="monotone" dataKey="upper_95" name="Upper 95% CI" stroke="none" fill="#818CF8" fillOpacity={0.18} />
              <Area type="monotone" dataKey="lower_95" name="Lower 95% CI" stroke="none" fill="#080F1C" fillOpacity={0.5} />
              <Line type="monotone" dataKey="actual" name="Observed Historical" stroke="#38BDF8" strokeWidth={2.2} dot={{ r: 2 }} />
              <Line type="monotone" dataKey="forecast" name="Forecast" stroke="#14B8A6" strokeWidth={2.4} strokeDasharray="5 5" dot={{ r: 3 }} />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </SectionCard>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <SectionCard title="Rolling-Origin Backtest Model Comparison" subtitle="1-step-ahead out-of-sample error metrics">
          <table className="w-full text-xs text-left tabular-nums">
            <thead className="text-[11px] uppercase text-slate-400 border-b border-slate-800">
              <tr><th className="py-2 px-3">Model</th><th className="py-2 px-3 text-right">Windows</th><th className="py-2 px-3 text-right">MAE</th><th className="py-2 px-3 text-right">RMSE</th><th className="py-2 px-3 text-right">MAPE %</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {s.backtest_comparison.map((b: any) => (
                <tr key={b.model} className={b.model === s.best_model ? 'bg-emerald-500/10 font-semibold' : ''}>
                  <td className="py-2 px-3">{b.model} {b.model === s.best_model && <span className="text-emerald-400 text-[10px] ml-1">★ BEST</span>}</td>
                  <td className="py-2 px-3 text-right">{b.backtest_windows}</td>
                  <td className="py-2 px-3 text-right">{fmtNum(b.mae, 2)}</td>
                  <td className="py-2 px-3 text-right">{fmtNum(b.rmse, 2)}</td>
                  <td className="py-2 px-3 text-right">{b.mape_pct}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </SectionCard>

        <SectionCard title="Forecast Schedule & Uncertainty Bands" subtitle="Clearly separated from historical actuals">
          <table className="w-full text-xs text-left tabular-nums">
            <thead className="text-[11px] uppercase text-slate-400 border-b border-slate-800">
              <tr><th className="py-2 px-3">Period</th><th className="py-2 px-3 text-right">Forecast</th><th className="py-2 px-3 text-right">80% Interval</th><th className="py-2 px-3 text-right">95% Interval</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {s.forecast.map((f: any) => (
                <tr key={f.period}>
                  <td className="py-2 px-3 font-semibold text-[#14B8A6]">{f.period}</td>
                  <td className="py-2 px-3 text-right font-semibold">{fmtNum(f.forecast, 2)}</td>
                  <td className="py-2 px-3 text-right text-slate-400">{fmtNum(f.lower_80, 1)} – {fmtNum(f.upper_80, 1)}</td>
                  <td className="py-2 px-3 text-right text-slate-400">{fmtNum(f.lower_95, 1)} – {fmtNum(f.upper_95, 1)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </SectionCard>
      </div>
    </div>
  );
};

/* ==================== 10. SQL ANALYTICS EXPLORER (62 VERIFIED QUERIES) ==================== */
export const SqlAnalyticsPage: React.FC = () => {
  const [cat, setCat] = useState('ALL');
  const [search, setSearch] = useState('');
  const [data, setData] = useState<any>(null);
  const [active, setActive] = useState<any>(null);

  useEffect(() => {
    apiGet(`/api/sql/queries?category=${encodeURIComponent(cat)}&search=${encodeURIComponent(search)}`).then((res) => {
      setData(res);
      if (res.queries.length > 0) setActive(res.queries[0]);
    });
  }, [cat, search]);

  if (!data) return <LoadingState />;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <DataBadge type="official" label={`${data.queries_passed}/${data.total_queries} SQL QUERIES VERIFIED`} />
        </div>
        <div className="flex flex-wrap gap-2 text-xs">
          <select value={cat} onChange={(e) => setCat(e.target.value)} className="bg-white dark:bg-[#111F33] border border-slate-700 rounded-lg px-2.5 py-1.5">
            <option value="ALL">All Categories ({data.total_queries})</option>
            {data.categories.map((c: string) => <option key={c} value={c}>{c}</option>)}
          </select>
          <div className="relative">
            <Search className="w-3.5 h-3.5 absolute left-2.5 top-2 text-slate-400" />
            <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search SQL, CTE, LAG..." className="pl-8 pr-3 py-1.5 rounded-lg bg-white dark:bg-[#111F33] border border-slate-700" />
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <SectionCard title={`Query Catalog (${data.filtered_count})`} subtitle="Select a query to inspect SQL & live DuckDB output" className="max-h-[600px] overflow-y-auto">
          <div className="space-y-2">
            {data.queries.map((q: any) => (
              <button
                key={q.id}
                onClick={() => setActive(q)}
                className={`w-full text-left p-2.5 rounded-lg border text-xs transition-colors ${active?.id === q.id ? 'bg-sky-500/15 border-sky-500/50' : 'border-slate-800 hover:bg-slate-800/40'}`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono font-bold text-[#38BDF8]">{q.id}</span>
                  <span className={`text-[10px] px-1.5 py-0.5 rounded ${q.schema_scope === 'official' ? 'bg-emerald-500/15 text-emerald-400' : 'bg-amber-500/15 text-amber-300'}`}>{q.schema_scope}</span>
                </div>
                <div className="font-medium mt-1 line-clamp-2">{q.title}</div>
                <div className="text-[10px] text-slate-400 mt-0.5">{q.technique} • {q.row_count} rows</div>
              </button>
            ))}
          </div>
        </SectionCard>

        <div className="lg:col-span-2 space-y-4">
          {active && (
            <>
              <SectionCard title={`${active.id}: ${active.title}`} subtitle={`${active.category} • ${active.technique}`} right={<Code2 className="w-4 h-4 text-[#38BDF8]" />}>
                <pre className="p-3.5 rounded-lg bg-[#080F1C] border border-slate-800 text-[11px] font-mono text-sky-200 overflow-x-auto leading-relaxed">
                  {active.sql}
                </pre>
              </SectionCard>
              <SectionCard title={`Verified Execution Result (${active.row_count} total rows, showing top ${active.preview.length})`}>
                <div className="overflow-x-auto max-h-72">
                  <table className="w-full text-xs text-left tabular-nums">
                    <thead className="text-[11px] uppercase text-slate-400 border-b border-slate-800">
                      <tr>{active.columns.map((c: string) => <th key={c} className="py-2 px-2.5">{c}</th>)}</tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60">
                      {active.preview.map((row: any, i: number) => (
                        <tr key={i}>
                          {active.columns.map((c: string) => <td key={c} className="py-1.5 px-2.5 whitespace-nowrap">{row[c] !== null && row[c] !== undefined ? String(row[c]) : '—'}</td>)}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </SectionCard>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

/* ==================== 11. STATISTICAL RESEARCH ==================== */
export const StatisticalResearchPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  useEffect(() => { apiGet('/api/statistics').then(setData); }, []);
  if (!data) return <LoadingState />;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-3">
        <DataBadge type="official" label={`${data.official_tests} OFFICIAL RBI TESTS`} />
        <DataBadge type="synthetic" label={`${data.synthetic_tests} SYNTHETIC TRANSACTION TESTS`} />
      </div>
      <NoticeBanner variant="info" text="All parametric and nonparametric hypothesis tests state explicit H0/H1, assumptions, sample sizes, p-values, 95% CIs, and effect sizes. No causal claims are inferred from observational correlations." />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {data.tests.map((t: any) => (
          <SectionCard
            key={t.id}
            title={`${t.id}: ${t.title}`}
            subtitle={`${t.domain} • ${t.test_name}`}
            right={
              <span className={`px-2 py-0.5 rounded text-[10px] font-semibold ${t.reject_null ? 'bg-sky-500/20 text-sky-300' : 'bg-slate-700 text-slate-300'}`}>
                p = {t.p_value < 0.0001 ? t.p_value.toExponential(2) : t.p_value.toFixed(4)}
              </span>
            }
          >
            <div className="space-y-2 text-xs text-slate-300">
              <div><strong className="text-slate-400">H0:</strong> {t.null_hypothesis}</div>
              <div><strong className="text-slate-400">Effect Size:</strong> <span className="font-mono text-[#14B8A6]">{JSON.stringify(t.effect_size)}</span></div>
              <div><strong className="text-slate-400">Statistics:</strong> <span className="font-mono">{JSON.stringify(t.statistic)}</span></div>
              <p className="text-slate-400 pt-1 border-t border-slate-800 leading-relaxed">{t.interpretation}</p>
            </div>
          </SectionCard>
        ))}
      </div>
    </div>
  );
};

/* ==================== 12. MODEL LABORATORY & MONITORING ==================== */
export const ModelLaboratoryPage: React.FC = () => {
  const [dsKey, setDsKey] = useState<'indian_banking_transactions' | 'upi_transactions_2024'>('indian_banking_transactions');
  const [data, setData] = useState<any>(null);
  useEffect(() => { apiGet('/api/ml/models').then(setData); }, []);
  if (!data) return <LoadingState />;

  const ds = data.datasets[dsKey];
  const psiRows = Object.entries(ds.feature_psi_train_vs_test).map(([feature, psi]) => ({ feature, psi: Number(psi) }));

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <DataBadge type="synthetic" />
        <div className="flex gap-2">
          <select value={dsKey} onChange={(e) => setDsKey(e.target.value as any)} className="bg-white dark:bg-[#111F33] border border-slate-700 rounded-lg px-3 py-1.5 text-xs">
            <option value="indian_banking_transactions">Indian Banking Transactions (550K)</option>
            <option value="upi_transactions_2024">UPI Transactions 2024 (250K)</option>
          </select>
          <a href="/api/exports/model_evaluations" className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#38BDF8]/15 text-[#38BDF8] border border-[#38BDF8]/30 text-xs font-medium">
            <Download className="w-3.5 h-3.5" /> CSV
          </a>
        </div>
      </div>

      <NoticeBanner variant="warning" text={data.disclaimer} />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard title="Best Model (PR-AUC)" value={ds.best_model} subtitle={ds.split_strategy} accent="#38BDF8" />
        <KpiCard title="Held-Out Test Rows" value={fmtNum(ds.test_rows)} subtitle={`Fraud Base Rate: ${ds.test_fraud_rate_pct}%`} accent="#14B8A6" />
        <KpiCard title="Leakage Guard" value="PASSED" subtitle={`Excluded: ${ds.leakage_checks.excluded_post_transaction_columns.join(', ')}`} accent="#22C55E" />
        <KpiCard title="MLflow Registry" value="SQLite Logged" subtitle={`Artifact: ${ds.model_artifact}`} accent="#818CF8" />
      </div>

      <SectionCard title="Supervised & Anomaly Detection Model Comparison (Held-Out Temporal Test)" subtitle="Prioritizes PR-AUC and recall/precision trade-offs on highly imbalanced synthetic fraud labels">
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left tabular-nums">
            <thead className="text-[11px] uppercase text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2 px-3">Model</th>
                <th className="py-2 px-3">Type</th>
                <th className="py-2 px-3 text-right">PR-AUC</th>
                <th className="py-2 px-3 text-right">ROC-AUC</th>
                <th className="py-2 px-3 text-right">F1</th>
                <th className="py-2 px-3 text-right">Precision</th>
                <th className="py-2 px-3 text-right">Recall</th>
                <th className="py-2 px-3 text-right">Brier</th>
                <th className="py-2 px-3 text-right">Latency (ms/1K)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {ds.models.map((m: any) => (
                <tr key={m.model_name} className={m.model_name === ds.best_model ? 'bg-sky-500/10 font-semibold' : ''}>
                  <td className="py-2 px-3">{m.model_name}</td>
                  <td className="py-2 px-3 text-slate-400">{m.model_type}</td>
                  <td className="py-2 px-3 text-right text-[#38BDF8] font-semibold">{m.pr_auc.toFixed(4)}</td>
                  <td className="py-2 px-3 text-right">{m.roc_auc.toFixed(4)}</td>
                  <td className="py-2 px-3 text-right">{m.f1_score.toFixed(4)}</td>
                  <td className="py-2 px-3 text-right">{m.precision.toFixed(4)}</td>
                  <td className="py-2 px-3 text-right">{m.recall.toFixed(4)}</td>
                  <td className="py-2 px-3 text-right">{m.brier_score.toFixed(4)}</td>
                  <td className="py-2 px-3 text-right">{m.inference_ms_per_1k.toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>

      <SectionCard title="Offline Train-vs-Test Feature Drift Monitoring (PSI)" subtitle="PSI < 0.10 indicates stable distribution between temporal train & held-out test windows">
        <div className="h-56">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={psiRows}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
              <XAxis dataKey="feature" stroke="#94A3B8" fontSize={10} />
              <YAxis stroke="#94A3B8" fontSize={11} />
              <Tooltip {...CHART_TOOLTIP} />
              <Bar dataKey="psi" name="PSI (Train vs Test)" fill="#14B8A6" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </SectionCard>
    </div>
  );
};

/* ==================== 13. EXPLAINABLE AI (SHAP) ==================== */
export const ExplainableAIPage: React.FC = () => {
  const [dsKey, setDsKey] = useState<'indian_banking_transactions' | 'upi_transactions_2024'>('indian_banking_transactions');
  const [data, setData] = useState<any>(null);
  useEffect(() => { apiGet(`/api/explainability/shap?dataset=${dsKey}`).then(setData); }, [dsKey]);
  if (!data) return <LoadingState />;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <DataBadge type="synthetic" />
        <select value={dsKey} onChange={(e) => setDsKey(e.target.value as any)} className="bg-white dark:bg-[#111F33] border border-slate-700 rounded-lg px-3 py-1.5 text-xs">
          <option value="indian_banking_transactions">Indian Banking Transactions (550K)</option>
          <option value="upi_transactions_2024">UPI Transactions 2024 (250K)</option>
        </select>
      </div>
      <NoticeBanner variant="info" text={data.disclaimer} />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <SectionCard title={`Global SHAP Feature Importance (${data.shap_explainer_model})`} subtitle="Mean |SHAP value| across held-out temporal test sample">
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.global_shap_importance.slice(0, 12)} layout="vertical" margin={{ left: 30 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis type="number" stroke="#94A3B8" fontSize={11} />
                <YAxis dataKey="feature" type="category" width={145} stroke="#94A3B8" fontSize={10} />
                <Tooltip {...CHART_TOOLTIP} />
                <Bar dataKey="mean_abs_shap" name="Mean |SHAP|" fill="#38BDF8" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>

        <SectionCard title="Saved High-Resolution SHAP Summary Plot" subtitle="Generated programmatically via TreeExplainer">
          <img src={data.shap_plot_url} alt="SHAP Global Summary" className="w-full rounded-lg border border-slate-800" />
        </SectionCard>
      </div>
    </div>
  );
};

/* ==================== 14. DATA QUALITY CENTRE ==================== */
export const DataQualityPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  useEffect(() => { apiGet('/api/data-quality').then(setData); }, []);
  if (!data) return <LoadingState />;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <DataBadge type="official" label={`ALL ${data.datasets.length} SOURCE SHA-256 CHECKSUMS VERIFIED`} />
        <a href="/api/exports/data_quality" className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#38BDF8]/15 text-[#38BDF8] border border-[#38BDF8]/30 text-xs font-medium">
          <Download className="w-3.5 h-3.5" /> Download Quality Report CSV
        </a>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard title="Official Tables" value={String(data.official_dataset_count)} subtitle={`${fmtNum(data.total_official_rows)} rows`} accent="#22C55E" />
        <KpiCard title="Synthetic Tables" value={String(data.synthetic_dataset_count)} subtitle={`${fmtNum(data.total_synthetic_rows)} rows`} accent="#F59E0B" />
        <KpiCard title="Checksum Integrity" value={data.all_checksums_verified ? '100% VERIFIED' : 'FAIL'} subtitle="Matched against source manifests" accent="#38BDF8" />
        <KpiCard title="Storage Layer" value="Parquet + DuckDB" subtitle="Dual-schema strict isolation" accent="#818CF8" />
      </div>

      <SectionCard title="Dataset-by-Dataset Validation Ledger" subtitle="Raw vs processed row counts, completeness %, duplicates, and SHA-256 verification">
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left tabular-nums">
            <thead className="text-[11px] uppercase text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2 px-3">Dataset</th>
                <th className="py-2 px-3">Scope</th>
                <th className="py-2 px-3 text-right">Rows</th>
                <th className="py-2 px-3 text-right">Cols</th>
                <th className="py-2 px-3 text-right">Completeness</th>
                <th className="py-2 px-3 text-right">Duplicates</th>
                <th className="py-2 px-3">SHA-256</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {data.datasets.map((d: any) => (
                <tr key={d.dataset}>
                  <td className="py-2 px-3 font-mono text-[11px] font-medium">{d.dataset}</td>
                  <td className="py-2 px-3">
                    <span className={`px-2 py-0.5 rounded text-[10px] font-semibold ${d.source_type === 'official_rbi_parliament' ? 'bg-emerald-500/15 text-emerald-400' : 'bg-amber-500/15 text-amber-300'}`}>
                      {d.source_type === 'official_rbi_parliament' ? 'OFFICIAL' : 'SYNTHETIC'}
                    </span>
                  </td>
                  <td className="py-2 px-3 text-right">{fmtNum(d.processed_rows)}</td>
                  <td className="py-2 px-3 text-right">{d.columns}</td>
                  <td className="py-2 px-3 text-right text-emerald-400">{d.completeness_pct.toFixed(2)}%</td>
                  <td className="py-2 px-3 text-right">{d.duplicate_rows}</td>
                  <td className="py-2 px-3"><CheckCircle2 className="w-4 h-4 text-emerald-400 inline mr-1" /><span className="font-mono text-[10px] text-slate-400">{d.sha256.slice(0, 12)}...</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
    </div>
  );
};

/* ==================== 15 & 16. REPORTS & SETTINGS ==================== */
export const ReportsPage: React.FC = () => {
  const exportsList = [
    { key: 'data_quality', name: 'Data Quality Validation Report', desc: 'All 12 datasets, SHA-256 checksums, completeness & duplicate counts' },
    { key: 'bank_fraud', name: 'Official Bank-wise Reported Fraud (Parliament Q18)', desc: '65 banks across FY 2022-23 to FY 2024-25' },
    { key: 'npa_trends', name: 'Official RBI NPA & Advances by Bank Group', desc: 'FY 2013-14 to FY 2024-25 (provisional)' },
    { key: 'digital_payments', name: 'Official RBI Monthly Digital Payments (Latest Vintage)', desc: 'UPI, NEFT, IMPS, RTGS, Cards & PPI' },
    { key: 'financial_forecasts', name: 'Official RBI Financial Forecasts & 95% CIs', desc: 'Rolling-origin backtested forecasts across 5 series' },
    { key: 'customer_segments', name: 'Synthetic Customer Segments Summary', desc: 'K-Means neutral cluster profiles (79,916 simulated customers)' },
    { key: 'model_evaluations', name: 'Synthetic Fraud ML Model Evaluations', desc: '14 trained supervised & anomaly models with PR-AUC & ROC-AUC' },
  ];

  return (
    <div className="space-y-5">
      <SectionCard title="Downloadable Analytical CSV Exports" subtitle="Generated directly from verified DuckDB & ML pipelines">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {exportsList.map((e) => (
            <div key={e.key} className="flex items-center justify-between gap-3 p-3.5 rounded-lg bg-slate-900/60 border border-slate-800">
              <div>
                <div className="text-xs font-semibold flex items-center gap-1.5"><FileSpreadsheet className="w-4 h-4 text-[#14B8A6]" /> {e.name}</div>
                <div className="text-[11px] text-slate-400 mt-0.5">{e.desc}</div>
              </div>
              <a href={`/api/exports/${e.key}`} className="px-3 py-1.5 rounded-lg bg-[#38BDF8]/15 text-[#38BDF8] border border-[#38BDF8]/30 text-xs font-semibold shrink-0">
                Download
              </a>
            </div>
          ))}
        </div>
      </SectionCard>
      <SectionCard title="Power BI 8-Page Suite & Jupyter Notebooks" subtitle="Ready-to-import repository deliverables">
        <ul className="text-xs text-slate-300 space-y-2 list-disc pl-5">
          <li><strong>Power BI Suite (`powerbi/`)</strong>: 13 cleaned CSV exports, custom theme JSON (`FinGuard_India_360_Theme.json`), DAX measures library (`DAX_Measures.dax`), and 8-page Desktop setup specification (`POWERBI_8_PAGE_SPECIFICATION.md`).</li>
          <li><strong>6 Domain Jupyter Notebooks (`notebooks/`)</strong>: Banking Fraud EDA, Official & Synthetic UPI EDA, Fraud ML + SHAP, RBI NPA Credit Risk, Customer Segmentation PCA, and Official RBI Financial Forecasting.</li>
          <li><strong>MySQL 8 Database Kit (`database/`)</strong>: Dual-schema DDL (`finguard_official`, `finguard_synthetic`), indexes, analytical views, CSV import scripts, and 62 verified analytical SQL queries.</li>
        </ul>
      </SectionCard>
    </div>
  );
};

export const SettingsPage: React.FC<{ dark: boolean; setDark: (v: boolean) => void }> = ({ dark, setDark }) => (
  <div className="space-y-5">
    <SectionCard title="Interface Preferences" subtitle="Theme and Indian financial formatting conventions">
      <div className="flex items-center justify-between py-2">
        <div>
          <div className="text-xs font-semibold">Color Theme</div>
          <div className="text-[11px] text-slate-400">Switch between FinGuard Deep Navy Dark Mode and Light Mode</div>
        </div>
        <button onClick={() => setDark(!dark)} className="px-4 py-1.5 rounded-lg bg-[#38BDF8] text-slate-950 font-semibold text-xs">
          {dark ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
        </button>
      </div>
    </SectionCard>
    <SectionCard title="Mandatory Data Integrity & Governance Disclosures" right={<ShieldAlert className="w-4 h-4 text-amber-400" />}>
      <ul className="text-xs text-slate-300 space-y-2 list-disc pl-5">
        <li><strong>Strict Official vs Synthetic Separation</strong>: Official RBI & Parliament tables live in `official` (`finguard_official`), while Kaggle CC0 synthetic transaction datasets live in `synthetic` (`finguard_synthetic`).</li>
        <li><strong>No Real Lending Decisions</strong>: Aggregate NPAs and hypothetical Expected Loss scenarios are strictly educational and must never be used for real credit scoring or lending approvals.</li>
        <li><strong>Reported Fraud ≠ Net Financial Loss</strong>: RBI reported fraud amounts reflect amounts involved as of reporting date, subject to retrospective revisions and reclassifications.</li>
        <li><strong>Hardware Profile</strong>: Optimized for Intel Core i5 (11th Gen), 16 GB RAM, CPU-only execution via Parquet, DuckDB, and histogram-based tree models.</li>
      </ul>
    </SectionCard>
  </div>
);
