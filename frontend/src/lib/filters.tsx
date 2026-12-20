import { createContext, useContext, useState, ReactNode } from 'react'
type F = { start: string; end: string; setStart: (s: string) => void; setEnd: (s: string) => void; qs: string }
const Ctx = createContext<F>(null as any)
export function FilterProvider({ children }: { children: ReactNode }) {
  const [start, setStart] = useState('2024-01-01'); const [end, setEnd] = useState('2024-12-31')
  return <Ctx.Provider value={{ start, end, setStart, setEnd, qs: `start=${start}&end=${end}` }}>{children}</Ctx.Provider>
}
export const useFilters = () => useContext(Ctx)
