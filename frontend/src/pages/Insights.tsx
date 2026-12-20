import { useState } from 'react'
import { Send, Sparkles } from 'lucide-react'
import { useApi, usePost } from '../lib/api'
import { Card, ErrorBox, Loading, PageTitle, DataTable, Caveat } from '../components/ui'

export default function Insights() {
  const ex = useApi<string[]>('/api/insights/examples'); const [q, setQ] = useState(''); const a = usePost<any>(); const [hist, setHist] = useState(0)
  const hs = useApi<any[]>(`/api/insights/history?h=${hist}`)
  const ask = async (text: string) => { setQ(text); await a.run('/api/insights/ask', { question: text }); setHist(h => h + 1) }
  const r = a.data
  return <div className="space-y-4"><PageTitle title="AI Insights" desc="A deterministic analytics assistant that maps supported questions to approved calculations. Answers are computed from the local database; unsupported questions are declined." />
    <Card><form onSubmit={e => { e.preventDefault(); q.trim().length >= 3 && ask(q) }} className="flex gap-2"><input aria-label="Question" className="input flex-1" placeholder="Ask a question about the data…" value={q} onChange={e => setQ(e.target.value)} /><button className="btn" disabled={a.loading}><Send size={14} />Ask</button></form>
      <div className="flex flex-wrap gap-2 mt-3">{ex.data?.map(e => <button key={e} className="btn-ghost !py-1 !text-xs" onClick={() => ask(e)}><Sparkles size={12} />{e}</button>)}</div></Card>
    {a.loading && <Loading label="Calculating from the database…" />}{a.error && <ErrorBox message={a.error} />}
    {r && !a.loading && <Card title={r.supported ? r.answer : 'Not a supported question'}>{r.supported ? <div className="space-y-3 text-sm">
      <dl className="grid md:grid-cols-2 gap-x-6 gap-y-2"><div><dt className="text-xs text-slate-500 uppercase">Reporting period</dt><dd>{r.reporting_period}</dd></div><div><dt className="text-xs text-slate-500 uppercase">Source datasets</dt><dd>{r.source_datasets.join(', ')}</dd></div>
        <div className="md:col-span-2"><dt className="text-xs text-slate-500 uppercase">Metric definition</dt><dd>{r.metric_definition}</dd></div><div><dt className="text-xs text-slate-500 uppercase">Numerator</dt><dd>{String(r.numerator)}</dd></div><div><dt className="text-xs text-slate-500 uppercase">Denominator</dt><dd>{String(r.denominator)}</dd></div></dl>
      <DataTable rows={r.results} searchable={false} /><div><p className="text-xs font-semibold text-slate-500 uppercase mb-1">Caveats</p><ul className="list-disc pl-5 text-slate-600 text-xs space-y-0.5">{r.caveats.map((c: string) => <li key={c}>{c}</li>)}</ul></div></div>
      : <div className="text-sm"><p className="mb-2">{r.answer}</p><ul className="list-disc pl-5">{r.supported_questions.map((s: string) => <li key={s}>{s}</li>)}</ul></div>}</Card>}
    <Card title="Query history" subtitle="Kept in memory for this server session"><DataTable rows={(hs.data || []).map(h => ({ asked_at: h.asked_at.replace('T', ' ').slice(0, 19), question: h.question, intent: h.intent || 'unrecognised' }))} searchable={false} /></Card>
    <Caveat>Every metric is calculated live from the DuckDB database. Unrecognised questions are declined rather than guessed.</Caveat></div>
}
