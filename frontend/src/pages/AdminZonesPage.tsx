import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { hazardsApi } from '../api/hazards.api'
import { ZoneManagementMap } from '../components/admin/ZoneManagementMap'

export function AdminZonesPage() {
  const queryClient = useQueryClient()
  const zones = useQuery({ queryKey: ['zones'], queryFn: hazardsApi.zones })
  const [editingId, setEditingId] = useState<string | null>(null)
  const [editingName, setEditingName] = useState('')
  const create = useMutation({
    mutationFn: hazardsApi.createZone,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['zones'] }),
  })
  const rename = useMutation({
    mutationFn: hazardsApi.renameZone,
    onSuccess: () => {
      setEditingId(null)
      setEditingName('')
      void queryClient.invalidateQueries({ queryKey: ['zones'] })
    },
  })
  const remove = useMutation({
    mutationFn: hazardsApi.deleteZone,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['zones'] }),
  })

  function drawZone(coordinates: number[][][]) {
    const name = window.prompt('Name this planning zone:')?.trim()
    if (name) create.mutate({ name, type: 'Polygon', coordinates })
  }

  return (
    <div>
      <div className="page-heading">
        <div>
          <span className="eyebrow">Spatial governance</span>
          <h1>Planning zones</h1>
          <p>Draw and maintain the shared geographic categories used in hazard reports.</p>
        </div>
        <span className="status-pill">{zones.data?.length ?? 0} zones</span>
      </div>
      <section className="panel map-panel">
        <ZoneManagementMap zones={zones.data ?? []} onCreate={drawZone} />
      </section>
      <section className="panel zone-admin-list">
        <h2>Zone management</h2>
        {zones.data?.length ? (
          <div className="table-wrap">
            <table>
              <thead><tr><th>Name</th><th>Created</th><th>Actions</th></tr></thead>
              <tbody>
                {zones.data.map((zone) => (
                  <tr key={zone.id}>
                    <td>
                      {editingId === zone.id ? (
                        <input
                          aria-label={`New name for ${zone.name}`}
                          value={editingName}
                          minLength={2}
                          maxLength={120}
                          autoFocus
                          onChange={(event) => setEditingName(event.target.value)}
                        />
                      ) : <strong>{zone.name}</strong>}
                    </td>
                    <td>{new Date(zone.created_at).toLocaleString()}</td>
                    <td>
                      {editingId === zone.id ? (
                        <div className="zone-row-actions">
                          <button
                            className="button primary"
                            disabled={editingName.trim().length < 2 || rename.isPending}
                            onClick={() => rename.mutate({ id: zone.id, name: editingName.trim() })}
                          >Save</button>
                          <button className="button ghost" onClick={() => setEditingId(null)}>Cancel</button>
                        </div>
                      ) : (
                        <div className="zone-row-actions">
                          <button
                            className="button ghost"
                            onClick={() => { setEditingId(zone.id); setEditingName(zone.name) }}
                          >Edit</button>
                          <button
                            className="button danger-text"
                            disabled={remove.isPending}
                            onClick={() => {
                              if (window.confirm(`Delete zone “${zone.name}”? This cannot be undone.`))
                                remove.mutate(zone.id)
                            }}
                          >Delete</button>
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : <p className="muted">No zones yet. Use the drawing control on the map to create one.</p>}
        {(create.isError || rename.isError || remove.isError) && (
          <div className="alert error">The zone operation could not be completed.</div>
        )}
      </section>
    </div>
  )
}
