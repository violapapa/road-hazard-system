import type { Hazard } from '../../types/hazard'

export function hazardsAtTime(
  hazards: Hazard[],
  seconds: number,
  tolerance = 0.35,
) {
  return hazards.filter(
    (item) =>
      Math.abs(item.frame_timestamp_seconds - seconds) <=
      tolerance + Number.EPSILON,
  )
}

export function hazardsDiscoveredByTime(hazards: Hazard[], seconds: number) {
  return [...hazards]
    .sort((left, right) =>
      left.frame_timestamp_seconds - right.frame_timestamp_seconds ||
      left.id.localeCompare(right.id),
    )
    .filter(
      (item) => item.frame_timestamp_seconds <= seconds + Number.EPSILON,
    )
}

export function hitTestHazard(hazards: Hazard[], x: number, y: number) {
  return [...hazards]
    .reverse()
    .find(
      (item) =>
        x >= item.bbox_x &&
        x <= item.bbox_x + item.bbox_width &&
        y >= item.bbox_y &&
        y <= item.bbox_y + item.bbox_height,
    )
}
