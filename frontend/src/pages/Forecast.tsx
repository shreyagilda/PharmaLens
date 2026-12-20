import { useState } from 'react'
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { useApi, fmt } from '../lib/api'
import { Caveat, Card, Field, PageTitle, State, DataTable } from '../components/ui'

const addMonths = (iso: string, n: number) => { const d = new Date(iso + 'T00:00:00Z'); d.setUTCMonth(d.getUTCMonth() + n); return d.toISOString().slice(0, 7) }

export default function Forecast() {
  const [p, setP] = useState({ g: 0, pers: '', disc: '', mkt: 0, h: 12 }); const [applied, setApplied] = useState(p)
  const url = `/api/forecast?horizon=${applied.h}&init_growth_pct=${applied.g}&market_growth_pct=${applied.mkt}` + (applied.pers !== '' ? `&persistence_pct=${applied.pers}` : '') + (applied.disc !== '' ? `&discontinuation_rate_pct=${applied.disc}` : '')
  const f = useApi<any>(url)
  const d = f.data; const hist = d?.history?.map((r: any) => ({ month: r.month.slice(0, 7), history: r.active_patients })) || []
  const last = d?.history?.at(-1)?.month || '2024-12-01'
  const rows = d ? Array.from({ length: applied.h }, (_, i) => ({ month: addMonths(last, i + 1), conservative: d.scenarios.conservative[i].active_patients, base: d.scenarios.base[i].active_patients, optimistic: d.scenarios.optimistic[i].active_patients, custom: d.custom?.[i]?.active_patients })) : []
  const chart = [...hist.slice(0, -1), { ...hist.at(-1), conservative: hist.at(-1)?.history, base: hist.at(-1)?.history, optimistic: hist.at(-1)?.history, custom: hist.at(-1)?.history }, ...rows]
  const inp = d?.baseline_inputs
  return <div className="space-y-4"><PageTitle title="Forecasting & Scenarios" desc="Transparent patient-flow projection: existing patients + new initiations − discontinuations." />
    <Caveat><b>Assumption-based scenarios, not a validated or machine-learned forecast.</b> Results move only with the assumptions below.</Caveat>
    <Card title="Scenario inputs" subtitle="Leave persistence / discontinuation blank to use observed baselines. Custom scenario appears as a dashed line."><div className="grid grid-cols-2 md:grid-cols-5 gap-3 items-end">
      <Field label="Initiation growth (% / month)"><input type="number" step="0.5" className="input" value={p.g} onChange={e => setP({ ...p, g: +e.target.value })} /></Field>
      <Field label={`6-mo persistence % (observed ${inp ? (inp.obs_persistence * 100).toFixed(1) : '…'})`}><input type="number" className="input" value={p.pers} placeholder="observed" onChange={e => setP({ ...p, pers: e.target.value })} /></Field>
      <Field label={`Discontinuation % / month (baseline ${inp ? (inp.base_attr * 100).toFixed(1) : '…'})`}><input type="number" step="0.5" className="input" value={p.disc} placeholder="baseline" onChange={e => setP({ ...p, disc: e.target.value })} /></Field>
      <Field label="Market growth (% / year)"><input type="number" className="input" value={p.mkt} onChange={e => setP({ ...p, mkt: +e.target.value })} /></Field>
      <Field label="Horizon (months)"><select className="input" value={p.h} onChange={e => setP({ ...p, h: +e.target.value })}>{[6, 12, 24, 36].map(h => <option key={h}>{h}</option>)}</select></Field></div>
      <div className="mt-3 flex gap-2"><button className="btn" onClick={() => setApplied(p)}>Run scenarios</button><button className="btn-ghost" onClick={() => { const z = { g: 0, pers: '', disc: '', mkt: 0, h: 12 }; setP(z); setApplied(z) }}>Reset</button></div></Card>
    <State loading={f.loading} error={f.error}>{d && <>
      <Card title="Projected active treated patients" subtitle="History (solid) and projections after Dec 2024"><ResponsiveContainer width="100%" height={340}><LineChart data={chart}><CartesianGrid stroke="#e2e8f0" strokeDasharray="3 3" /><XAxis dataKey="month" fontSize={11} minTickGap={24} /><YAxis fontSize={11} /><Tooltip /><Legend />
        <Line dataKey="history" name="Observed" stroke="#1b3760" strokeWidth={2.5} dot={false} /><Line dataKey="conservative" name="Conservative" stroke="#8fa6bf" strokeWidth={2} dot={false} /><Line dataKey="base" name="Base" stroke="#3b6ea5" strokeWidth={2.5} dot={false} /><Line dataKey="optimistic" name="Optimistic" stroke="#0f9d94" strokeWidth={2} dot={false} />{d.custom && <Line dataKey="custom" name="Custom" stroke="#d97706" strokeDasharray="5 4" strokeWidth={2.5} dot={false} />}</LineChart></ResponsiveContainer></Card>
      <div className="grid lg:grid-cols-2 gap-4"><Card title="Scenario comparison (end of horizon)"><DataTable searchable={false} rows={[...Object.keys(d.scenarios), ...(d.custom ? ['custom'] : [])].map(n => { const r = (n === 'custom' ? d.custom : d.scenarios[n]); const e = r.at(-1); const dd = d.preset_definitions[n]; return { scenario: n, active_patients: e.active_patients, total_initiations: Math.round(r.reduce((a: number, x: any) => a + x.initiations, 0)), total_discontinuations: Math.round(r.reduce((a: number, x: any) => a + x.discontinuations, 0)), vs_today_pct: +((e.active_patients / inp.active0 - 1) * 100).toFixed(1), init_growth_pct: dd?.init_growth_pct ?? applied.g, market_growth_pct: dd?.market_growth_pct ?? applied.mkt } })} /></Card>
        <Card title="Baseline inputs from data"><DataTable searchable={false} rows={[{ input: 'Active patients (Dec 2024)', value: fmt(inp.active0) }, { input: 'Baseline monthly initiations (last 6 mo mean)', value: fmt(inp.base_init, 1) }, { input: 'Baseline monthly attrition', value: (inp.base_attr * 100).toFixed(1) + '%' }, { input: 'Observed 6-month persistence', value: (inp.obs_persistence * 100).toFixed(1) + '%' }]} /></Card></div>
      <Card title="Month-by-month projection"><DataTable rows={rows} /></Card>
      <Card title="Assumptions & methodology"><ul className="list-disc pl-5 text-sm space-y-1 text-slate-700">{d.assumptions.map((a: string) => <li key={a}>{a}</li>)}</ul><p className="text-xs text-slate-500 mt-2">Presets — conservative: −1%/mo initiations, −5 pts persistence, +15% attrition; optimistic: +1.5%/mo, +5 pts, −10% attrition, +5%/yr market growth.</p></Card></>}</State></div>
}
