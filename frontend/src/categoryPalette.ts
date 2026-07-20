// Validated categorical palette (dataviz skill, light surface #fff): all checks PASS.
// The sub-3:1 contrast WARN is covered by the direct labels in the donut/budget legends.
const PALETTE = ['#2a78d6', '#008300', '#e87ba4', '#eda100', '#1baf7a', '#eb6834']
const OTHER = '#898781'

export type DonutSlice = { category: string; spent_clp: number; color: string }

export function buildSlices(data: { category: string; spent_clp: number }[]): DonutSlice[] {
  const sorted = [...data].filter((item) => item.spent_clp > 0).sort((a, b) => b.spent_clp - a.spent_clp)
  const slices: DonutSlice[] = sorted.slice(0, 6).map((item, index) => ({ ...item, color: PALETTE[index] }))
  const rest = sorted.slice(6)
  if (rest.length) slices.push({ category: 'Otros', spent_clp: rest.reduce((sum, item) => sum + item.spent_clp, 0), color: OTHER })
  return slices
}
