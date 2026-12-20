import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { Activity, BarChart3, BookOpen, Database, FileText, LineChart, Pill, Sparkles, Users, Menu, Globe2 } from 'lucide-react'
import { useState } from 'react'
import { useFilters } from '../lib/filters'
import { DISCLAIMER } from './ui'

export const NAV = [
  { to: '/', label: 'Executive Overview', icon: Activity }, { to: '/patients', label: 'Patient Intelligence', icon: Users }, { to: '/treatment', label: 'Treatment Analytics', icon: Pill },
  { to: '/market', label: 'Market Intelligence', icon: BarChart3 }, { to: '/access', label: 'Pricing & Reimbursement', icon: Globe2 }, { to: '/forecast', label: 'Forecasting & Scenarios', icon: LineChart }, { to: '/explorer', label: 'Data Explorer', icon: Database },
  { to: '/insights', label: 'AI Insights', icon: Sparkles }, { to: '/reports', label: 'Reports & Exports', icon: FileText }, { to: '/methodology', label: 'Methodology', icon: BookOpen }]

const PRESETS: Record<string, [string, string]> = { 'FY 2024': ['2024-01-01', '2024-12-31'], 'H2 2024': ['2024-07-01', '2024-12-31'], 'Q4 2024': ['2024-10-01', '2024-12-31'], 'FY 2023': ['2023-01-01', '2023-12-31'], 'All data': ['2023-01-01', '2024-12-31'] }

export default function Layout() {
  const { pathname } = useLocation(); const f = useFilters(); const [open, setOpen] = useState(false)
  const page = NAV.find(n => n.to === pathname)
  return <div className="min-h-screen flex">
    <aside className={`bg-navy-900 text-slate-200 w-64 shrink-0 flex-col fixed md:sticky top-0 h-screen z-30 ${open ? 'flex' : 'hidden md:flex'}`}>
      <div className="px-5 py-5 border-b border-white/10"><div className="flex items-center gap-2 text-white font-bold text-lg"><span className="w-7 h-7 rounded-lg bg-teal-500 grid place-items-center"><Pill size={16} /></span>PharmaLens</div><p className="text-[11px] text-slate-400 mt-1">Healthcare Intelligence &amp; Commercial Analytics</p></div>
      <nav className="flex-1 p-3 space-y-0.5 overflow-y-auto">{NAV.map(n => <NavLink key={n.to} to={n.to} end onClick={() => setOpen(false)} className={({ isActive }) => `flex items-center gap-3 px-3 py-2 rounded-lg text-sm ${isActive ? 'bg-white/10 text-white border-l-2 border-teal-500' : 'hover:bg-white/5 text-slate-300'}`}><n.icon size={16} />{n.label}</NavLink>)}</nav>
      <p className="p-4 text-[10px] text-slate-400 leading-snug border-t border-white/10">{DISCLAIMER}</p></aside>
    <div className="flex-1 min-w-0 flex flex-col">
      <header className="bg-white border-b border-slate-200 px-4 md:px-6 py-3 flex flex-wrap items-center gap-3 sticky top-0 z-20">
        <button className="md:hidden btn-ghost !p-1.5" aria-label="Menu" onClick={() => setOpen(!open)}><Menu size={16} /></button>
        <nav aria-label="Breadcrumb" className="text-sm text-slate-500">PharmaLens <span className="mx-1">/</span> <span className="text-navy-900 font-medium">{page?.label}</span></nav>
        <div className="ml-auto flex flex-wrap items-end gap-2 text-xs">
          <select className="input" aria-label="Period preset" value="" onChange={e => { const p = PRESETS[e.target.value]; if (p) { f.setStart(p[0]); f.setEnd(p[1]) } }}><option value="">Period preset…</option>{Object.keys(PRESETS).map(k => <option key={k}>{k}</option>)}</select>
          <input type="date" className="input" aria-label="Start date" min="2023-01-01" max="2024-12-31" value={f.start} onChange={e => f.setStart(e.target.value)} />
          <span className="pb-2 text-slate-400">to</span>
          <input type="date" className="input" aria-label="End date" min="2023-01-01" max="2024-12-31" value={f.end} onChange={e => f.setEnd(e.target.value)} /></div></header>
      <main className="flex-1 p-4 md:p-6 max-w-[1400px] w-full mx-auto"><Outlet /></main>
      <footer className="px-6 py-3 text-[11px] text-slate-500 border-t border-slate-200 bg-white">{DISCLAIMER}</footer></div></div>
}
