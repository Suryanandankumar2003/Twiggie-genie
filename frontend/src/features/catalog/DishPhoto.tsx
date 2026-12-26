import Box from '@mui/material/Box'
import { useState } from 'react'

import Katori from '../../components/Katori'
import { dishPhotoFor } from './dishPhotos'

export default function DishPhoto({
  baseName,
  alt,
  size,
}: {
  baseName: string
  alt: string
  size: number
}) {
  const photo = dishPhotoFor(baseName)
  const [failed, setFailed] = useState(false)
  if (!photo || failed) return <Katori food={baseName} size={size} />
  return (
    <Box
      component="img"
      src={photo}
      alt={alt}
      loading="lazy"
      onError={() => setFailed(true)}
      sx={{
        display: 'block',
        width: size,
        height: size,
        flexShrink: 0,
        objectFit: 'cover',
        borderRadius: 2.5,
        bgcolor: 'action.hover',
      }}
    />
  )
}
