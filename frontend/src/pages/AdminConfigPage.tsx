import { FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { adminApi } from '../api/admin.api'

export function AdminConfigPage() {
  const client = useQueryClient()
  const config = useQuery({
    queryKey: ['admin-config'],
    queryFn: adminApi.config,
  })
  const update = useMutation({
    mutationFn: adminApi.updateConfig,
    onSuccess: () => client.invalidateQueries({ queryKey: ['admin-config'] }),
  })
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    const weights = Object.fromEntries(
      (config.data?.classes ?? []).map((item) => [
        item.code,
        Number(data.get(`weight-${item.code}`)),
      ]),
    )
    update.mutate({
      confidence_threshold: Number(data.get('confidence')),
      severity_low_max: Number(data.get('low')),
      severity_medium_max: Number(data.get('medium')),
      video_retention_days: Number(data.get('retention')),
      hazard_dedup_distance_m: Number(data.get('dedup')),
      class_weights: weights,
    })
  }
  if (!config.data)
    return <div className="loading-screen">Loading configuration...</div>
  return (
    <div>
      <div className="page-heading">
        <div>
          <span className="eyebrow">Dynamic runtime settings</span>
          <h1>AI configuration</h1>
          <p>
            Workers read these values from the database for every task; no
            restart is required.
          </p>
        </div>
      </div>
      <form className="panel form-grid" onSubmit={submit}>
        <label>
          Confidence threshold
          <input
            name="confidence"
            type="number"
            min="0"
            max="1"
            step="0.001"
            defaultValue={config.data.confidence_threshold}
            required
          />
        </label>
        <label>
          Deduplication distance (m)
          <input
            name="dedup"
            type="number"
            min="0.01"
            max="100"
            step="0.01"
            defaultValue={config.data.hazard_dedup_distance_m}
            required
          />
        </label>
        <label>
          Low severity maximum
          <input
            name="low"
            type="number"
            min="0"
            max="1"
            step="0.001"
            defaultValue={config.data.severity_low_max}
            required
          />
        </label>
        <label>
          Medium severity maximum
          <input
            name="medium"
            type="number"
            min="0"
            max="1"
            step="0.001"
            defaultValue={config.data.severity_medium_max}
            required
          />
        </label>
        <label>
          Video retention (days)
          <input
            name="retention"
            type="number"
            min="1"
            max="3650"
            defaultValue={config.data.video_retention_days}
            required
          />
        </label>
        <div />
        <div className="wide">
          <h3>Hazard class weights</h3>
          <div className="form-grid">
            {config.data.classes.map((item) => (
              <label key={item.code}>
                {item.code}
                <input
                  name={`weight-${item.code}`}
                  type="number"
                  min="0"
                  max="1"
                  step="0.001"
                  defaultValue={item.weight}
                  required
                />
              </label>
            ))}
          </div>
        </div>
        {update.isSuccess && (
          <div className="alert success wide">
            Configuration saved and available to new processing tasks.
          </div>
        )}
        <div>
          <button className="button primary" disabled={update.isPending}>
            Save configuration
          </button>
        </div>
      </form>
    </div>
  )
}
