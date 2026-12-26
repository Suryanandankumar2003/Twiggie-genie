import { useEffect } from 'react'
import { CircleMarker, MapContainer, TileLayer, useMapEvents } from 'react-leaflet'

import 'leaflet/dist/leaflet.css'

export interface MapCoordinate {
  lat: number
  lng: number
}

interface MapLocationPickerProps {
  center: MapCoordinate
  position: MapCoordinate | null
  onPick: (coordinate: MapCoordinate) => void
}

export default function MapLocationPicker({ center, position, onPick }: MapLocationPickerProps) {
  return (
    <MapContainer
      center={[center.lat, center.lng]}
      zoom={position ? 16 : 12}
      scrollWheelZoom
      style={{ height: 320, width: '100%', borderRadius: 12 }}
      aria-label="Map for choosing a delivery location"
    >
      <TileLayer
        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
      />
      <CenterOnChange center={center} />
      <MapClick onPick={onPick} />
      {position ? (
        <CircleMarker
          center={[position.lat, position.lng]}
          radius={9}
          pathOptions={{ color: '#d84932' }}
        />
      ) : null}
    </MapContainer>
  )
}

function CenterOnChange({ center }: { center: MapCoordinate }) {
  const map = useMapEvents({})
  useEffect(() => {
    map.setView([center.lat, center.lng], map.getZoom())
  }, [center, map])
  return null
}

function MapClick({ onPick }: Pick<MapLocationPickerProps, 'onPick'>) {
  useMapEvents({
    click: ({ latlng }) => onPick({ lat: latlng.lat, lng: latlng.lng }),
  })
  return null
}
