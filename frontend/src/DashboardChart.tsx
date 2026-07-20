import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

import { clp } from './api/client'

export default function DashboardChart({ data }: { data: { category: string; spent_clp: number }[] }) {
  return <ResponsiveContainer width="100%" height={280}><BarChart data={data} margin={{ left: 8, right: 16 }}><CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey="category" tick={{ fontSize: 12 }} /><YAxis tickFormatter={(value) => `${Math.round(Number(value) / 1000)}k`} /><Tooltip formatter={(value) => clp(Number(value))} /><Bar dataKey="spent_clp" fill="#287a62" radius={[3, 3, 0, 0]} /></BarChart></ResponsiveContainer>
}
