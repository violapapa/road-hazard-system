import { FormEvent, useState } from 'react'
import { useQuery } from '@tanstack/react-query'

import { hazardsApi, type HazardFilters } from '../api/hazards.api'

function download(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  URL.revokeObjectURL(url)
}

export function PlannerReportsPage() {
  const [filters, setFilters] = useState<HazardFilters>({})
  const [exporting, setExporting] = useState(false)
  const hazards = useQuery({
    queryKey: ['hazards', filters],
    queryFn: () => hazardsApi.list(filters),
  })
  const zones = useQuery({ queryKey: ['zones'], queryFn: hazardsApi.zones })

  function apply(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    const from = String(data.get('from') || '')
    const to = String(data.get('to') || '')
    setFilters({
      class: String(data.get('class') || '') || undefined,
      level: String(data.get('level') || '') || undefined,
      zone_id: String(data.get('zone_id') || '') || undefined,
      from: from ? new Date(`${from}T00:00:00`).toISOString() : undefined,
      to: to ? new Date(`${to}T23:59:59.999`).toISOString() : undefined,
    })
  }

  async function exportReport(format: 'csv' | 'pdf') {
    setExporting(true)
    try {
      download(
        await hazardsApi.export(format, filters),
        `hazard-report.${format}`,
      )
    } finally {
      setExporting(false)
    }
  }

  return (
    <div>
      <div className="page-heading">
        <div>
          <span className="eyebrow">SD-04 · Prioritization</span>
          <h1>Hazard reports</h1>
          <p>Preview the exact ordered dataset before exporting it.</p>
        </div>
      </div>
      <form className="panel filter-bar" onSubmit={apply}>
        <label>
          Hazard class
          <select name="class">
            <option value="">All classes</option>
            <option value="pothole">Pothole</option>
            <option value="debris">Debris</option>
            <option value="pedestrian_at_risk">Pedestrian at risk</option>
            <option value="flood">Flood</option>
          </select>
        </label>
        <label>
          Severity
          <select name="level">
            <option value="">All levels</option>
            <option>HIGH</option>
            <option>MEDIUM</option>
            <option>LOW</option>
          </select>
        </label>
        <label>
          Planning zone
          <select name="zone_id">
            <option value="">All zones</option>
            {zones.data?.map((zone) => (
              <option value={zone.id} key={zone.id}>
                {zone.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          From
          <input name="from" type="date" />
        </label>
        <label>
          To
          <input name="to" type="date" />
        </label>
        <button className="button primary">Apply filters</button>
      </form>
      <div className="report-actions">
        <strong>
          {hazards.data?.total ?? 0} results · highest severity first
        </strong>
        <div>
          <button
            className="button ghost"
            disabled={exporting}
            onClick={() => void exportReport('csv')}
          >
            Export CSV
          </button>
          <button
            className="button ghost"
            disabled={exporting}
            onClick={() => void exportReport('pdf')}
          >
            Export PDF
          </button>
        </div>
      </div>
      <section className="panel table-wrap">
        <table>
          <thead>
            <tr>
              <th>Class</th>
              <th>Level</th>
              <th>Severity</th>
              <th>Confidence</th>
              <th>Coordinates</th>
              <th>Detected</th>
            </tr>
          </thead>
          <tbody>
            {hazards.data?.items.map((item) => (
              <tr key={item.id}>
                <td>{item.class_label}</td>
                <td>
                  <span
                    className={`status-pill ${item.severity_level.toLowerCase()}`}
                  >
                    {item.severity_level}
                  </span>
                </td>
                <td>{item.severity_score.toFixed(3)}</td>
                <td>{(item.confidence_score * 100).toFixed(1)}%</td>
                <td>
                  {item.latitude == null
                    ? 'No GPS'
                    : `${item.latitude.toFixed(5)}, ${item.longitude!.toFixed(5)}`}
                </td>
                <td>{new Date(item.detected_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  )
}
