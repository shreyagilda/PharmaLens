import ReactMarkdown from 'react-markdown'
import { useApi } from '../lib/api'
import { Card, PageTitle, State, DataTable } from '../components/ui'

export default function Methodology() {
  const m = useApi<any>('/api/methodology')
  return <div className="space-y-4"><PageTitle title="Methodology & Data Dictionary" desc="Definitions, assumptions, cohort rules, data-quality rules and known limitations." />
    <State loading={m.loading} error={m.error}>{m.data && <><Card><article className="prose-doc max-w-3xl"><ReactMarkdown>{m.data.markdown.replace(/^# Methodology/, '# Methodology')}</ReactMarkdown></article></Card>
      <h2 className="text-lg font-bold text-navy-900 pt-2">Data dictionary</h2>
      {Object.entries<any>(m.data.data_dictionary).map(([t, v]) => <Card key={t} title={t} subtitle={v.description}><DataTable searchable={false} pageSize={20} rows={Object.entries(v.columns).map(([column, description]) => ({ column, description }))} /></Card>)}</>}</State></div>
}
