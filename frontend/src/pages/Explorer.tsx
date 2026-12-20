import { useState } from 'react'
import { Play } from 'lucide-react'
import { api, useApi, usePost, fmt } from '../lib/api'
import { Caveat, Card, ErrorBox, Loading, PageTitle, State, DataTable } from '../components/ui'

const sevColor: Record<string, string> = { Critical: 'bg-red-100 text-red-800', High: 'bg-orange-100 text-orange-800', Medium: 'bg-amber-100 text-amber-800', Low: 'bg-slate-100 text-slate-700' }

function Catalogue() {
  const cat = useApi<any[]>('/api/explorer/catalogue'); const [sel, setSel] = useState('patients')
  const pv = useApi<any>(`/api/explorer/preview/${sel}?limit=20`); const ms = useApi<any[]>(`/api/explorer/missing/${sel}`)
  const t = cat.data?.find(x => x.table === sel)
  return <State loading={cat.loading} error={cat.error}><div className="grid lg:grid-cols-[260px_1fr] gap-4"><Card title="Dataset catalogue"><ul className="space-y-1">{cat.data?.map(x => <li key={x.table}><button onClick={() => setSel(x.table)} className={`w-full text-left px-2.5 py-1.5 rounded-lg text-sm flex justify-between ${sel === x.table ? 'bg-teal-50 text-teal-700 font-medium' : 'hover:bg-slate-100'}`}><span>{x.table}</span><span className="text-slate-500">{fmt(x.records)}</span></button></li>)}</ul></Card>
    <div className="space-y-4"><Card title={sel} subtitle={t?.description}><h4 className="text-xs font-semibold text-slate-500 uppercase mb-1">Data dictionary, types &amp; missing values</h4>
      <DataTable searchable={false} pageSize={12} rows={(t?.columns || []).map((c: any) => ({ column: c.name, type: c.type, missing: ms.data?.find(m => m.column === c.name)?.missing, missing_pct: ms.data?.find(m => m.column === c.name)?.missing_pct, description: c.description }))} /></Card>
      <Card title="Table preview (first 20 rows)"><State loading={pv.loading} error={pv.error}>{pv.data && <DataTable searchable={false} pageSize={10} rows={pv.data.rows.map((r: any[]) => Object.fromEntries(pv.data.columns.map((c: string, i: number) => [c, r[i]])))} />}</State></Card></div></div></State>
}

function Quality() {
  const d = useApi<any>('/api/data-quality')
  return <State loading={d.loading} error={d.error}>{d.data && <div className="space-y-4"><div className="grid grid-cols-3 gap-3">{[['Total checks', d.data.total_checks], ['Passed', d.data.passed], ['Failed', d.data.failed]].map(([l, v]) => <div key={l as string} className="card p-4"><p className="text-xs text-slate-500 uppercase">{l}</p><p className="text-2xl font-bold text-navy-900">{v}</p></div>)}</div>
    <Card title="Automated data-quality checks" subtitle="Problem records are flagged and excluded from analysis views — never silently deleted."><div className="overflow-x-auto"><table className="w-full text-sm"><thead className="bg-slate-50 text-slate-600"><tr>{['ID', 'Check', 'Table', 'Severity', 'Affected', '%', 'Status', 'Recommended remediation'].map(h => <th key={h} className="text-left px-3 py-2 font-medium">{h}</th>)}</tr></thead><tbody>{d.data.checks.map((c: any) => <tr key={c.id} className="border-t border-slate-100 align-top"><td className="px-3 py-1.5">{c.id}</td><td className="px-3 py-1.5">{c.name}</td><td className="px-3 py-1.5">{c.table}</td><td className="px-3 py-1.5"><span className={`px-2 py-0.5 rounded-full text-xs ${sevColor[c.severity]}`}>{c.severity}</span></td><td className="px-3 py-1.5">{fmt(c.affected_records)} / {fmt(c.records_checked)}</td><td className="px-3 py-1.5">{c.affected_pct}</td><td className="px-3 py-1.5"><span className={c.status === 'passed' ? 'text-teal-600' : 'text-red-600'}>{c.status}</span></td><td className="px-3 py-1.5 text-slate-600 min-w-[260px]">{c.remediation}</td></tr>)}</tbody></table></div></Card></div>}</State>
}

function SqlEditor() {
  const ex = useApi<any[]>('/api/explorer/examples'); const [sql, setSql] = useState('SELECT brand, count(*) AS fills FROM rx_clean GROUP BY brand ORDER BY fills DESC')
  const q = usePost<any>()
  return <div className="space-y-4"><Card title="Read-only SQL editor" subtitle="SELECT / WITH only. Use rx_clean for the analysis-ready prescriptions. Results capped at 1,000 rows."><div className="space-y-2">
    <select className="input" aria-label="Example queries" defaultValue="" onChange={e => e.target.value && setSql(ex.data![+e.target.value].sql)}><option value="">Predefined examples…</option>{ex.data?.map((e, i) => <option key={e.name} value={i}>{e.name}</option>)}</select>
    <textarea aria-label="SQL" className="input w-full font-mono text-xs h-36" value={sql} onChange={e => setSql(e.target.value)} spellCheck={false} />
    <div className="flex items-center gap-3"><button className="btn" disabled={q.loading} onClick={() => q.run('/api/explorer/query', { sql })}><Play size={14} />Run query</button>
      {q.data && <span className={`text-sm ${q.data.status === 'success' ? 'text-teal-600' : 'text-red-600'}`}>{q.data.status === 'success' ? `Success · ${q.data.row_count} rows · ${q.data.duration_ms} ms${q.data.truncated ? ' · truncated' : ''}` : `Error · ${q.data.duration_ms} ms`}</span>}</div></div></Card>
    {q.loading && <Loading label="Running…" />}{q.error && <ErrorBox message={q.error} />}{q.data?.status === 'error' && <ErrorBox message={q.data.error} />}
    {q.data?.status === 'success' && <Card title="Results"><DataTable rows={q.data.rows.map((r: any[]) => Object.fromEntries(q.data.columns.map((c: string, i: number) => [c, r[i]])))} /></Card>}</div>
}

export default function Explorer() {
  const [tab, setTab] = useState('catalogue')
  return <div className="space-y-4"><PageTitle title="Data Explorer" desc="Dataset catalogue, profiling, data-quality validation and a safe read-only SQL workspace." />
    <div className="flex gap-1 border-b border-slate-200">{[['catalogue', 'Catalogue & dictionary'], ['quality', 'Data quality'], ['sql', 'SQL editor']].map(([k, l]) => <button key={k} onClick={() => setTab(k)} className={`px-4 py-2 text-sm -mb-px border-b-2 ${tab === k ? 'border-teal-500 text-teal-700 font-medium' : 'border-transparent text-slate-500 hover:text-slate-800'}`}>{l}</button>)}</div>
    {tab === 'catalogue' ? <Catalogue /> : tab === 'quality' ? <Quality /> : <SqlEditor />}
    <Caveat>Synthetic data with deliberately injected defects (duplicates, missing fields, invalid dates, unmapped codes, orphan keys). Foreign keys are logical on transactional tables so defects can be detected.</Caveat></div>
}
