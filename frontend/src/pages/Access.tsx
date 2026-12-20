import { useMemo, useState } from 'react'
import { useApi, api } from '../lib/api'
import { Card, ErrorBox, Loading, PageTitle, DataTable, Caveat } from '../components/ui'
import { Activity, ArrowUpRight, BadgeCheck, BookOpen, FileSearch, Filter, UploadCloud } from 'lucide-react'

type Row = Record<string, any>
export default function Access() {
  const overview = useApi<any>('/api/access/overview')
  const [country,setCountry] = useState('')
  const [product,setProduct] = useState('')
  const [tab,setTab] = useState<'pricing'|'reimbursement'|'sources'|'findings'>('pricing')
  const [uploading,setUploading] = useState(false)
  const [message,setMessage] = useState('')
  const [error,setError] = useState('')
  const [refresh,setRefresh] = useState(0)
  const endpoint = tab === 'pricing' ? `/api/access/pricing?country=${encodeURIComponent(country)}&product=${encodeURIComponent(product)}`
    : tab === 'reimbursement' ? `/api/access/reimbursement?country=${encodeURIComponent(country)}&product=${encodeURIComponent(product)}`
    : tab === 'sources' ? '/api/access/sources' : '/api/access/findings'
  const rows = useApi<Row[]>(endpoint + (endpoint.includes('?') ? '&' : '?') + `refresh=${refresh}`)
  const countries = overview.data?.countries || []
  const stats = overview.data?.counts || {}
  const doUpload = async (file?: File) => {
    if (!file) return
    setUploading(true); setMessage(''); setError('')
    try {
      const form = new FormData(); form.append('file',file)
      const res = await fetch('/api/access/documents/extract',{method:'POST',body:form})
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'Upload failed')
      setMessage(`${data.findings.length} candidate evidence excerpts extracted from ${file.name}. All require human review.`)
      setTab('findings'); setRefresh(x=>x+1)
    } catch(e:any) { setError(e.message) } finally { setUploading(false) }
  }
  const review = async (id:string,status:string) => {
    try { const res = await fetch(`/api/access/findings/${id}`,{method:'PATCH',headers:{'Content-Type':'application/json'},body:JSON.stringify({status,note:'Reviewed in PharmaLens evidence workspace'})}); if(!res.ok) throw new Error('Could not save review decision'); setRefresh(x=>x+1) }
    catch(e:any) { setError(e.message) }
  }
  const cols = useMemo(() => {
    if (tab==='pricing') return ['product','country','currency','price','price_type','unit_basis','effective_date','data_status','source_title']
    if (tab==='reimbursement') return ['product','country','status','restriction','effective_date','data_status','source_title']
    if (tab==='sources') return ['id','title','publisher','url','publication_date','accessed_date','verification_status']
    return ['filename','page_number','finding_type','finding_text','review_status','reviewer_note']
  },[tab])
  const displayRows = (rows.data || []).map(r=>Object.fromEntries(cols.map(c=>[c,r[c] ?? '—'])))
  return <div className="space-y-5">
    <PageTitle title="Pricing & Reimbursement Intelligence" desc="Evidence-led market access research workspace. Compare illustrative records, inspect source provenance and review extracted report excerpts." />
    <div className="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
      <div className="font-semibold flex items-center gap-2"><BadgeCheck size={16}/> Data integrity notice</div>
      <p className="mt-1">The starter records are fictional demonstrations, not actual country pricing or reimbursement policy. Replace them with verified public evidence before using the platform for real-world analysis.</p>
    </div>
    {overview.loading ? <Loading label="Loading access workspace…" /> : overview.error ? <ErrorBox message={overview.error}/> : <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
      {Object.entries(stats).map(([k,v])=><div key={k} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm"><div className="text-xs uppercase tracking-wide text-slate-500">{k.replaceAll('_',' ')}</div><div className="text-2xl font-semibold text-slate-900 mt-2">{String(v)}</div></div>)}
    </div>}
    <div className="grid lg:grid-cols-[1.5fr_1fr] gap-4">
      <Card title="Research filters" subtitle="Narrow evidence by geography and product">
        <div className="grid sm:grid-cols-2 gap-3">
          <label className="text-xs font-medium text-slate-600">Country<select className="input w-full mt-1" value={country} onChange={e=>setCountry(e.target.value)}><option value="">All countries</option>{countries.map((c:string)=><option key={c}>{c}</option>)}</select></label>
          <label className="text-xs font-medium text-slate-600">Product<input className="input w-full mt-1" value={product} onChange={e=>setProduct(e.target.value)} placeholder="Search product"/></label>
        </div>
      </Card>
      <Card title="Document evidence intake" subtitle="Extract candidate excerpts from a PDF for human verification">
        <label className={`flex items-center justify-center gap-2 rounded-xl border border-dashed border-teal-400 bg-teal-50 p-4 text-sm font-medium text-teal-800 cursor-pointer hover:bg-teal-100 ${uploading?'opacity-50':''}`}>
          <UploadCloud size={18}/>{uploading?'Extracting text…':'Upload research PDF'}
          <input type="file" accept="application/pdf" className="hidden" disabled={uploading} onChange={e=>doUpload(e.target.files?.[0])}/>
        </label>
        <p className="text-xs text-slate-500 mt-2">Maximum 15 MB. Text extraction is rule-based; it does not generate or validate conclusions.</p>
      </Card>
    </div>
    {message && <div className="rounded-lg bg-emerald-50 border border-emerald-200 p-3 text-sm text-emerald-800">{message}</div>}
    {error && <ErrorBox message={error}/>}
    <Card>
      <div className="flex flex-wrap gap-2 mb-4">
        {(['pricing','reimbursement','sources','findings'] as const).map(t=><button key={t} onClick={()=>setTab(t)} className={`px-3 py-2 rounded-lg text-sm font-medium capitalize ${tab===t?'bg-slate-900 text-white':'bg-slate-100 text-slate-600 hover:bg-slate-200'}`}>{t==='findings'?'Extracted findings':t}</button>)}
      </div>
      {rows.loading?<Loading label="Loading evidence…"/>:rows.error?<ErrorBox message={rows.error}/>:<DataTable rows={displayRows} searchable/>}
      {tab==='findings' && <div className="mt-4 space-y-2">{(rows.data||[]).filter(r=>r.review_status==='pending').map(r=><div key={r.id} className="flex flex-wrap items-center justify-between gap-2 border-t pt-3 text-sm"><div><span className="font-semibold">{r.filename} · page {r.page_number}</span><p className="text-slate-600">{r.finding_text}</p></div><div className="flex gap-2"><button className="btn" onClick={()=>review(r.id,'verified')}>Verify</button><button className="btn-ghost" onClick={()=>review(r.id,'rejected')}>Reject</button></div></div>)}</div>}
    </Card>
    <Caveat>Price types and unit bases must be comparable before interpreting differences. Currency values are not converted. All extracted excerpts remain unverified until a human reviewer checks the original document.</Caveat>
  </div>
}
