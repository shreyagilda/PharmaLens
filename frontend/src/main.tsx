import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import './index.css'
import Layout from './components/Layout'
import { FilterProvider } from './lib/filters'
import Overview from './pages/Overview'; import Patients from './pages/Patients'; import Treatment from './pages/Treatment'; import Market from './pages/Market'
import Access from './pages/Access'; import Forecast from './pages/Forecast'; import Explorer from './pages/Explorer'; import Insights from './pages/Insights'; import Reports from './pages/Reports'; import Methodology from './pages/Methodology'

ReactDOM.createRoot(document.getElementById('root')!).render(<React.StrictMode><FilterProvider><BrowserRouter><Routes><Route element={<Layout />}>
  <Route path="/" element={<Overview />} /><Route path="/patients" element={<Patients />} /><Route path="/treatment" element={<Treatment />} /><Route path="/market" element={<Market />} />
  <Route path="/access" element={<Access />} /><Route path="/forecast" element={<Forecast />} /><Route path="/explorer" element={<Explorer />} /><Route path="/insights" element={<Insights />} /><Route path="/reports" element={<Reports />} /><Route path="/methodology" element={<Methodology />} />
</Route></Routes></BrowserRouter></FilterProvider></React.StrictMode>)
