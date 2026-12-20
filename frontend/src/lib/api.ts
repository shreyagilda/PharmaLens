import { useEffect, useState, useCallback } from 'react'

export async function api<T = any>(url: string, body?: any): Promise<T> {
  const res = await fetch(url, body === undefined ? undefined : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
  if (!res.ok) {
    let msg = `Request failed (${res.status})`
    try { const j = await res.json(); msg = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail) } catch {}
    throw new Error(msg)
  }
  return res.json()
}

export function useApi<T = any>(url: string | null) {
  const [data, setData] = useState<T | null>(null)
  const [loading, setLoading] = useState(!!url)
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    if (!url) return
    let live = true
    setLoading(true); setError(null)
    api<T>(url).then(d => live && setData(d)).catch(e => live && setError(e.message)).finally(() => live && setLoading(false))
    return () => { live = false }
  }, [url])
  return { data, loading, error }
}

export function usePost<T = any>() {
  const [data, setData] = useState<T | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const run = useCallback(async (url: string, body: any) => {
    setLoading(true); setError(null)
    try { const d = await api<T>(url, body); setData(d); return d } catch (e: any) { setError(e.message) } finally { setLoading(false) }
  }, [])
  return { data, loading, error, run }
}

export const fmt = (n: any, d = 0) => (n == null || isNaN(n) ? '—' : Number(n).toLocaleString('en-US', { maximumFractionDigits: d, minimumFractionDigits: d }))
export const COLORS = ['#0f9d94', '#3b6ea5', '#8fa6bf', '#5b7083', '#b6c4d3', '#1b3760']
export const BRAND_COLORS: Record<string, string> = { Zentara: '#0f9d94', Corvexa: '#3b6ea5', Lumiril: '#8fa6bf', Aveltra: '#5b7083', Nodaxin: '#b6c4d3' }
