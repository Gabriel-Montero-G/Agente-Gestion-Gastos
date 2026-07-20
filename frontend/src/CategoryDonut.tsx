import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'

import { clp } from './api/client'
import type { DonutSlice } from './categoryPalette'

export default function CategoryDonut({ slices }: { slices: DonutSlice[] }) {
  const total = slices.reduce((sum, item) => sum + item.spent_clp, 0)
  return (
    <div className="donut-wrap">
      <div className="donut-figure">
        <ResponsiveContainer width="100%" height={200}>
          <PieChart>
            <Pie data={slices} dataKey="spent_clp" nameKey="category" innerRadius={58} outerRadius={88} paddingAngle={2} stroke="#fff" strokeWidth={2}>
              {slices.map((slice) => <Cell key={slice.category} fill={slice.color} />)}
            </Pie>
            <Tooltip formatter={(value, name) => [clp(Number(value)), String(name)]} />
          </PieChart>
        </ResponsiveContainer>
        <div className="donut-center"><span>Total</span><strong>{clp(total)}</strong></div>
      </div>
      <ul className="donut-legend">
        {slices.map((slice) => (
          <li key={slice.category}>
            <span className="dot" style={{ background: slice.color }} />
            <span className="legend-name">{slice.category}</span>
            <strong>{clp(slice.spent_clp)}</strong>
          </li>
        ))}
      </ul>
    </div>
  )
}
