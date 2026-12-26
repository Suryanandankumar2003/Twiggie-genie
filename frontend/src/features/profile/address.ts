// Older versions saved the location source in the required street field.
export function isLocationLabel(street: string): boolean {
  return /^(map|device)\s+location$/i.test(street.trim())
}
