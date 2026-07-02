import { FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { mediaApi } from '../api/media.api'
import type { Vehicle } from '../types/media'

function VehicleCard({ vehicle }: { vehicle: Vehicle }) {
  const queryClient = useQueryClient()
  const update = useMutation({
    mutationFn: (payload: Parameters<typeof mediaApi.updateVehicle>[1]) =>
      mediaApi.updateVehicle(vehicle.id, payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['vehicles'] }),
  })

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    update.mutate({
      plate_number: String(data.get('plate')),
      camera_mount_height_m: String(data.get('height')),
      camera_tilt_angle_deg: String(data.get('tilt')),
      camera_horizontal_fov_deg: String(data.get('fov')),
      is_active: data.get('active') === 'on',
    })
  }

  return (
    <form className="vehicle-card" onSubmit={submit}>
      <div>
        <strong>Vehicle ID: <code>{vehicle.id}</code></strong>
        <span className={vehicle.is_active ? 'pill success' : 'pill'}>
          {vehicle.is_active ? 'Active' : 'Inactive'}
        </span>
      </div>
      <label>
        Plate number
        <input name="plate" defaultValue={vehicle.plate_number} required />
      </label>
      <div className="form-grid">
        <label>
          Mount height (m)
          <input name="height" type="number" min="0.01" max="99" step="0.01" defaultValue={vehicle.camera_mount_height_m} required />
        </label>
        <label>
          Downward tilt (°)
          <input name="tilt" type="number" min="-90" max="90" step="0.01" defaultValue={vehicle.camera_tilt_angle_deg} required />
        </label>
      </div>
      <label>
        Horizontal field of view (°)
        <input name="fov" type="number" min="1" max="180" step="0.01" defaultValue={vehicle.camera_horizontal_fov_deg} required />
      </label>
      <label className="checkbox-row">
        <input name="active" type="checkbox" defaultChecked={vehicle.is_active} />
        <span>Active for uploads</span>
      </label>
      {update.isError && <div className="alert error">Vehicle could not be updated.</div>}
      {update.isSuccess && <div className="alert success">Vehicle updated.</div>}
      <div className="vehicle-update-action">
        <button className="button ghost" disabled={update.isPending}>Update vehicle</button>
      </div>
    </form>
  )
}

export function OperatorVehiclePage() {
  const queryClient = useQueryClient()
  const vehicles = useQuery({ queryKey: ['vehicles'], queryFn: mediaApi.vehicles })
  const create = useMutation({
    mutationFn: mediaApi.createVehicle,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['vehicles'] }),
  })

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const data = new FormData(form)
    create.mutate(
      {
        plate_number: String(data.get('plate')),
        camera_mount_height_m: String(data.get('height')),
        camera_tilt_angle_deg: String(data.get('tilt')),
        camera_horizontal_fov_deg: String(data.get('fov')),
      },
      { onSuccess: () => form.reset() },
    )
  }

  return (
    <div>
      <div className="page-heading">
        <div>
          <span className="eyebrow">Calibration</span>
          <h1>My vehicles</h1>
          <p>Register and update vehicle identifiers and camera geometry.</p>
        </div>
      </div>
      <div className="two-column">
        <form className="panel form-panel" onSubmit={submit}>
          <h2>Register dashcam vehicle</h2>
          <label>Plate number<input name="plate" placeholder="AB 123 CD" required /></label>
          <div className="form-grid">
            <label>Mount height (m)<input name="height" type="number" min="0.01" max="99" step="0.01" required /></label>
            <label>Downward tilt (°)<input name="tilt" type="number" min="-90" max="90" step="0.01" required /></label>
          </div>
          <label>Horizontal field of view (°)<input name="fov" type="number" min="1" max="180" step="0.01" required /></label>
          {create.isError && <div className="alert error">Vehicle could not be saved.</div>}
          <button className="button primary" disabled={create.isPending}>Save vehicle</button>
        </form>
        <section className="panel">
          <h2>Registered vehicles</h2>
          {vehicles.data?.length
            ? vehicles.data.map((vehicle) => <VehicleCard vehicle={vehicle} key={vehicle.id} />)
            : <p className="muted">No vehicle calibrated yet.</p>}
        </section>
      </div>
    </div>
  )
}
