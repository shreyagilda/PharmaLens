import { useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { useApi, usePost, fmt } from '../lib/api'
import { Caveat, Card, ErrorBox, Field, Kpi, Loading, PageTitle, DataTable } from '../components/ui'

const blank = { disease: '', dx_from: '', dx_to: '', age_min: '', age_max: '', gender: '', region: '', brand: '', psp: '' }
const clean = (f: any) => ({ disease: f.disease || null, dx_from: f.dx_from || null, dx_to: f.dx_to || null, age_min: f.age_min === '' ? null : +f.age_min, age_max: f.age_max === '' ? null : +f.age_max, gender: f.gender || null, region: f.region ? +f.region : null, brand: f.brand || null, psp: f.psp === '' ? null : f.psp === 'yes' })

function FilterForm({ f, set, opts, title }: any) {
  const u = (k: string) => (e: any) => set({ ...f, [k]: e.target.value })
  return <div className="space-y-2"><h4 className="text-sm font-semibold text-navy-900">{title}</h4><div className="grid grid-cols-2 md:grid-cols-4 gap-2">
    <Field label="Disease"><select className="input" value={f.disease} onChange={u('disease')}><option value="">Any</option>{opts?.diseases.map((d: string) => <option key={d}>{d}</option>)}</select></Field>
    <Field label="Diagnosed from"><input type="date" className="input" value={f.dx_from} onChange={u('dx_from')} /></Field><Field label="Diagnosed to"><input type="date" className="input" value={f.dx_to} onChange={u('dx_to')} /></Field>
    <Field label="Gender"><select className="input" value={f.gender} onChange={u('gender')}><option value="">Any</option><option value="F">Female</option><option value="M">Male</option></select></Field>
    <Field label="Age min"><input type="number" className="input" value={f.age_min} onChange={u('age_min')} /></Field><Field label="Age max"><input type="number" className="input" value={f.age_max} onChange={u('age_max')} /></Field>
    <Field label="Region"><select className="input" value={f.region} onChange={u('region')}><option value="">Any</option>{opts?.regions.map((r: any) => <option key={r.region_id} value={r.region_id}>{r.region_name}</option>)}</select></Field>
    <Field label="Treatment (any fill)"><select className="input" value={f.brand} onChange={u('brand')}><option value="">Any</option>{opts?.brands.map((b: string) => <option key={b}>{b}</option>)}</select></Field>
    <Field label="Programme enrolment"><select className="input" value={f.psp} onChange={u('psp')}><option value="">Any</option><option value="yes">Enrolled</option><option value="no">Not enrolled</option></select></Field></div></div>
}

function Summary({ s }: { s: any }) {
  if (s.empty) return <Caveat>No patients match these criteria.</Caveat>
  return <div className="space-y-4"><div className="grid grid-cols-2 lg:grid-cols-5 gap-3"><Kpi label="Cohort size" value={s.size} /><Kpi label="Treated" value={s.treated} hint={`${s.treated_pct}% of cohort`} /><Kpi label="Treated %" value={s.treated_pct} suffix="%" /><Kpi label="New patients" value={s.new_patients} /><Kpi label="Existing patients" value={s.existing_patients} /></div>
    <div className="grid lg:grid-cols-3 gap-4">
      <Card title="Patient funnel"><ResponsiveContainer width="100%" height={200}><BarChart data={s.funnel} layout="vertical" margin={{ left: 50 }}><XAxis type="number" fontSize={11} /><YAxis type="category" dataKey="stage" width={130} fontSize={11} /><Tooltip /><Bar dataKey="patients" fill="#3b6ea5" /></BarChart></ResponsiveContainer></Card>
      <Card title="Age bands" subtitle={`Median age ${s.median_age}. Cells < 5 suppressed.`}><ResponsiveContainer width="100%" height={200}><BarChart data={s.age_bands}><XAxis dataKey="band" fontSize={11} /><YAxis fontSize={11} /><Tooltip /><Bar dataKey="patients" fill="#0f9d94" /></BarChart></ResponsiveContainer></Card>
      <Card title="Gender"><DataTable rows={s.gender} searchable={false} /></Card></div>
    <div className="grid lg:grid-cols-2 gap-4"><Card title="Geographic distribution"><DataTable rows={s.geography} searchable={false} /></Card>
      <Card title="Monthly new initiations"><ResponsiveContainer width="100%" height={220}><LineChart data={s.monthly_trend}><CartesianGrid stroke="#e2e8f0" strokeDasharray="3 3" /><XAxis dataKey="month" tickFormatter={m => m.slice(2, 7)} fontSize={11} /><YAxis fontSize={11} /><Tooltip /><Line dataKey="new_initiations" stroke="#0f9d94" strokeWidth={2} dot={false} /></LineChart></ResponsiveContainer></Card></div>
    <Card title="Inclusion & exclusion criteria"><div className="grid md:grid-cols-2 gap-4 text-sm"><div><p className="font-medium mb-1">Inclusion</p><ul className="list-disc pl-5 space-y-0.5 text-slate-700">{s.criteria.inclusion.map((c: string) => <li key={c}>{c}</li>)}</ul></div><div><p className="font-medium mb-1">Exclusion / handling</p><ul className="list-disc pl-5 space-y-0.5 text-slate-700">{s.criteria.exclusion.map((c: string) => <li key={c}>{c}</li>)}</ul></div></div><p className="text-xs text-slate-500 mt-2">{s.privacy_note}</p></Card></div>
}

export default function Patients() {
  const opts = useApi<any>('/api/cohort/options'); const [a, setA] = useState<any>(blank); const [b, setB] = useState<any>({ ...blank, gender: 'M' }); const [cmp, setCmp] = useState(false)
  const one = usePost<any>(); const two = usePost<any>()
  const run = () => cmp ? two.run('/api/cohort/compare', { cohort_a: clean(a), cohort_b: clean(b) }) : one.run('/api/cohort/summary', clean(a))
  useEffect(() => { one.run('/api/cohort/summary', clean(blank)) }, [])
  const loading = one.loading || two.loading, error = cmp ? two.error : one.error
  return <div className="space-y-4"><PageTitle title="Patient Intelligence" desc="Build cohorts, compare populations and review funnels. Only aggregated, non-identifiable results are returned." />
    <Card><div className="space-y-4"><FilterForm f={a} set={setA} opts={opts.data} title="Cohort A" />{cmp && <FilterForm f={b} set={setB} opts={opts.data} title="Cohort B" />}
      <div className="flex items-center gap-3"><button className="btn" onClick={run} disabled={loading}>Build cohort</button><button className="btn-ghost" onClick={() => { setA(blank); setB(blank) }}>Reset</button><label className="text-sm flex items-center gap-2"><input type="checkbox" checked={cmp} onChange={e => setCmp(e.target.checked)} />Compare two cohorts</label></div></div></Card>
    {error && <ErrorBox message={error} />}{loading && <Loading label="Building cohort…" />}
    {!loading && !cmp && one.data && <Summary s={one.data} />}
    {!loading && cmp && two.data && <div className="space-y-4"><Card title="Cohort comparison"><DataTable rows={two.data.comparison} searchable={false} /><div className="mt-2"><Caveat>{two.data.caveat}</Caveat></div></Card><div className="grid xl:grid-cols-2 gap-4"><div><h3 className="font-semibold mb-2">Cohort A</h3><Summary s={two.data.cohort_a} /></div><div><h3 className="font-semibold mb-2">Cohort B</h3><Summary s={two.data.cohort_b} /></div></div></div>}</div>
}
