import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { useApi, BRAND_COLORS } from '../lib/api'
import { useFilters } from '../lib/filters'
import { Caveat, Card, PageTitle, State, DataTable } from '../components/ui'

export default function Market() {
  const { qs } = useFilters(); const s = useApi<any>(`/api/market/summary?${qs}`); const t = useApi<any[]>('/api/market/trend')
  const pivot = (key: string) => t.data ? Object.values(t.data.reduce((a: any, r: any) => { (a[r.m] ||= { m: r.m })[r.brand] = r[key]; return a }, {})) : []
  const brands = s.data?.brands.map((b: any) => b.brand) || []
  return <div className="space-y-4"><PageTitle title="Market Intelligence" desc="Brand sales, share, growth, regional performance and competitor benchmarking." />
    <State loading={s.loading} error={s.error}>{s.data && <>
      <Card title="Commercial insights"><ul className="space-y-1.5 text-sm list-disc pl-5">{s.data.insights.map((i: string) => <li key={i}>{i}</li>)}</ul><div className="mt-3"><Caveat>{s.data.caveat}</Caveat></div></Card>
      <Card title="Brand benchmarking" subtitle="Units, sales, share and growth for the selected period"><DataTable rows={s.data.brands.map(({ brand, therapy_class, units, sales, new_starts, unit_share_pct, sales_share_pct, yoy_unit_growth_pct, mom_unit_growth_pct }: any) => ({ brand, therapy_class, units, sales_usd: Math.round(sales), new_patient_starts: new_starts, unit_share_pct, sales_share_pct, yoy_pct: yoy_unit_growth_pct, mom_pct: mom_unit_growth_pct }))} searchable={false} />
        {!s.data.yoy_available && <p className="text-xs text-slate-500 mt-2">Year-over-year growth is unavailable because the prior-year period is outside the data window.</p>}</Card>
      <div className="grid lg:grid-cols-2 gap-4"><Card title="Unit share by brand"><ResponsiveContainer width="100%" height={250}><BarChart data={s.data.brands}><CartesianGrid stroke="#e2e8f0" strokeDasharray="3 3" /><XAxis dataKey="brand" fontSize={11} /><YAxis unit="%" fontSize={11} /><Tooltip formatter={(v: any) => `${v}%`} /><Legend /><Bar dataKey="unit_share_pct" name="Unit share" fill="#3b6ea5" radius={[4, 4, 0, 0]} /><Bar dataKey="sales_share_pct" name="Sales share" fill="#0f9d94" radius={[4, 4, 0, 0]} /></BarChart></ResponsiveContainer></Card>
        <Card title="Product mix by therapy class"><DataTable rows={s.data.product_mix} searchable={false} /></Card></div>
      <Card title="Regional performance" subtitle={`${s.data.own_brand} share of market units by region`}><DataTable rows={s.data.regional} /></Card></>}</State>
    <div className="grid lg:grid-cols-2 gap-4"><Card title="Market-share trend"><State loading={t.loading} error={t.error}><ResponsiveContainer width="100%" height={260}><LineChart data={pivot('share_pct') as any[]}><CartesianGrid stroke="#e2e8f0" strokeDasharray="3 3" /><XAxis dataKey="m" tickFormatter={m => m.slice(2, 7)} fontSize={11} /><YAxis unit="%" fontSize={11} /><Tooltip /><Legend />{brands.map((b: string) => <Line key={b} dataKey={b} stroke={BRAND_COLORS[b]} dot={false} strokeWidth={2} />)}</LineChart></ResponsiveContainer></State></Card>
      <Card title="New patient starts (market-level)"><State loading={t.loading} error={t.error}><ResponsiveContainer width="100%" height={260}><LineChart data={pivot('new_starts') as any[]}><CartesianGrid stroke="#e2e8f0" strokeDasharray="3 3" /><XAxis dataKey="m" tickFormatter={m => m.slice(2, 7)} fontSize={11} /><YAxis fontSize={11} /><Tooltip /><Legend />{brands.map((b: string) => <Line key={b} dataKey={b} stroke={BRAND_COLORS[b]} dot={false} strokeWidth={2} />)}</LineChart></ResponsiveContainer></State></Card></div></div>
}
