import { useState } from 'react'
import { Download, FileSpreadsheet, FileText } from 'lucide-react'
import { useApi } from '../lib/api'
import { useFilters } from '../lib/filters'
import { Caveat, Card, PageTitle, State, DataTable } from '../components/ui'

export default function Reports() {
  const { qs, start, end } = useFilters(); const ds = useApi<Record<string, string>>('/api/reports/datasets'); const [name, setName] = useState('regional'); const [n, setN] = useState(0)
  const hist = useApi<any[]>(`/api/reports/history?n=${n}`); const bump = () => setTimeout(() => setN(x => x + 1), 1500)
  return <div className="space-y-4"><PageTitle title="Reports & Exports" desc={`Filtered exports for ${start} to ${end} (global period filter). Every file lists its period, sources and limitations.`} />
    <div className="grid lg:grid-cols-3 gap-4">
      <Card title="CSV export" subtitle="One dataset, filtered to the selected period"><div className="space-y-3"><select className="input w-full" aria-label="Dataset" value={name} onChange={e => setName(e.target.value)}>{Object.keys(ds.data || {}).map(k => <option key={k}>{k}</option>)}</select><p className="text-xs text-slate-500">Source: {ds.data?.[name]}</p><a className="btn" href={`/api/reports/csv/${name}?${qs}`} onClick={bump}><Download size={14} />Download CSV</a></div></Card>
      <Card title="Excel workbook" subtitle="About sheet + all KPI and analytic datasets"><a className="btn" href={`/api/reports/excel?${qs}`} onClick={bump}><FileSpreadsheet size={14} />Download Excel</a></Card>
      <Card title="PDF executive report" subtitle="KPIs, comparison, insights, brand performance, methodology, sources, limitations"><a className="btn" href={`/api/reports/pdf?${qs}`} onClick={bump}><FileText size={14} />Download PDF</a></Card></div>
    <Card title="Report generation history"><State loading={hist.loading} error={hist.error}><DataTable rows={hist.data || []} /></State><button className="btn-ghost mt-2" onClick={() => setN(x => x + 1)}>Refresh history</button></Card>
    <Caveat>Exports contain aggregated synthetic data only. Reports are saved to the /reports folder of the repository as well as downloaded.</Caveat></div>
}
