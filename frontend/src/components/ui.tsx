import { ReactNode, useMemo, useState } from 'react'
import { AlertTriangle, ArrowDownRight, ArrowUpRight, Loader2, Search } from 'lucide-react'
import { flexRender, getCoreRowModel, getFilteredRowModel, getSortedRowModel, useReactTable, SortingState, ColumnDef } from '@tanstack/react-table'
import { fmt } from '../lib/api'

export const DISCLAIMER = 'Demonstration environment using synthetic healthcare and commercial data. Not intended for clinical decision-making.'

export function Card({ title, subtitle, children, right, className = '' }: { title?: string; subtitle?: string; children: ReactNode; right?: ReactNode; className?: string }) {
  return <section className={`card p-4 ${className}`}>{(title || right) && <header className="flex items-start justify-between mb-3 gap-2"><div>{title && <h3 className="font-semibold text-sm text-navy-900">{title}</h3>}{subtitle && <p className="text-xs text-slate-500 mt-0.5">{subtitle}</p>}</div>{right}</header>}{children}</section>
}
export function Loading({ label = 'Loading…' }: { label?: string }) { return <div className="flex items-center gap-2 text-sm text-slate-500 py-8 justify-center"><Loader2 className="animate-spin" size={16} />{label}</div> }
export function ErrorBox({ message }: { message: string }) { return <div role="alert" className="flex items-start gap-2 text-sm bg-red-50 border border-red-200 text-red-800 rounded-lg p-3"><AlertTriangle size={16} className="mt-0.5 shrink-0" /><span>{message}</span></div> }
export function State({ loading, error, children }: { loading: boolean; error: string | null; children: ReactNode }) { return error ? <ErrorBox message={error} /> : loading ? <Loading /> : <>{children}</> }

export function Kpi({ label, value, suffix = '', delta, hint }: { label: string; value: any; suffix?: string; delta?: number | null; hint?: string }) {
  return <div className="card p-4" title={hint}><p className="text-xs font-medium text-slate-500 uppercase tracking-wide">{label}</p>
    <p className="text-2xl font-bold text-navy-900 mt-1">{typeof value === 'number' ? fmt(value, suffix === '%' ? 1 : 0) : value}{suffix}</p>
    {delta != null && <p className={`text-xs mt-1 flex items-center gap-1 ${delta >= 0 ? 'text-teal-600' : 'text-red-600'}`}>{delta >= 0 ? <ArrowUpRight size={14} /> : <ArrowDownRight size={14} />}{Math.abs(delta)}% vs previous period</p>}</div>
}
export function Field({ label, children }: { label: string; children: ReactNode }) { return <label className="text-xs font-medium text-slate-600 flex flex-col gap-1">{label}{children}</label> }
export function Caveat({ children }: { children: ReactNode }) { return <p className="text-xs text-slate-500 bg-slate-50 border border-slate-200 rounded-lg p-2.5">{children}</p> }
export const PageTitle = ({ title, desc }: { title: string; desc: string }) => <div className="mb-4"><h1 className="text-xl font-bold text-navy-900">{title}</h1><p className="text-sm text-slate-500">{desc}</p></div>

export function DataTable({ rows, columns, searchable = true, pageSize = 10 }: { rows: any[]; columns?: string[]; searchable?: boolean; pageSize?: number }) {
  const [sorting, setSorting] = useState<SortingState>([]); const [filter, setFilter] = useState(''); const [page, setPage] = useState(0)
  const cols = useMemo<ColumnDef<any>[]>(() => (columns || (rows[0] ? Object.keys(rows[0]) : [])).map(k => ({ accessorKey: k, header: k.replace(/_/g, ' '), cell: (c: any) => { const v = c.getValue(); return typeof v === 'number' ? fmt(v, Number.isInteger(v) ? 0 : 2) : v == null ? '—' : String(v) } })), [rows, columns])
  const t = useReactTable({ data: rows, columns: cols, state: { sorting, globalFilter: filter }, onSortingChange: setSorting, onGlobalFilterChange: setFilter, getCoreRowModel: getCoreRowModel(), getSortedRowModel: getSortedRowModel(), getFilteredRowModel: getFilteredRowModel() })
  const all = t.getRowModel().rows; const pages = Math.max(1, Math.ceil(all.length / pageSize)); const shown = all.slice(page * pageSize, page * pageSize + pageSize)
  if (!rows.length) return <p className="text-sm text-slate-500 py-4">No rows to display.</p>
  return <div>{searchable && <div className="relative mb-2 max-w-xs"><Search size={14} className="absolute left-2.5 top-2.5 text-slate-400" /><input className="input pl-8 w-full" placeholder="Search table…" value={filter} onChange={e => { setFilter(e.target.value); setPage(0) }} /></div>}
    <div className="overflow-x-auto border border-slate-200 rounded-lg"><table className="w-full text-sm"><thead className="bg-slate-50 text-slate-600">{t.getHeaderGroups().map(g => <tr key={g.id}>{g.headers.map(h => <th key={h.id} onClick={h.column.getToggleSortingHandler()} className="text-left font-medium px-3 py-2 capitalize cursor-pointer select-none whitespace-nowrap">{flexRender(h.column.columnDef.header, h.getContext())}{{ asc: ' ▲', desc: ' ▼' }[h.column.getIsSorted() as string] ?? ''}</th>)}</tr>)}</thead>
      <tbody>{shown.map(r => <tr key={r.id} className="border-t border-slate-100 hover:bg-slate-50">{r.getVisibleCells().map(c => <td key={c.id} className="px-3 py-1.5 whitespace-nowrap">{flexRender(c.column.columnDef.cell, c.getContext())}</td>)}</tr>)}</tbody></table></div>
    {pages > 1 && <div className="flex items-center justify-end gap-2 mt-2 text-xs text-slate-500"><button className="btn-ghost !py-1" disabled={page === 0} onClick={() => setPage(page - 1)}>Prev</button>Page {page + 1} / {pages}<button className="btn-ghost !py-1" disabled={page >= pages - 1} onClick={() => setPage(page + 1)}>Next</button></div>}</div>
}
