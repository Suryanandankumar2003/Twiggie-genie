import { describe, expect, it } from 'vitest'

import { DISH_PHOTOS, dishPhotoFor } from '../../src/features/catalog/dishPhotos'

describe('dish photo catalog', () => {
  it('maps only explicitly reviewed canonical dish names to local photos', () => {
    expect(Object.keys(DISH_PHOTOS)).toHaveLength(47)
    expect(dishPhotoFor('Assorted Indian Sweets')).toBe('/images/dishes/assorted-indian-sweets.jpg')
    expect(dishPhotoFor('Aloo Paratha')).toBe('/images/dishes/aloo-paratha.jpg')
    expect(dishPhotoFor('Veg Hakka Noodles')).toBe('/images/dishes/veg-hakka-noodles.jpg')
    expect(dishPhotoFor('Paneer Biryani')).toBe('/images/dishes/paneer-biryani.jpg')
    expect(dishPhotoFor('Mysore Masala Dosa')).toBe('/images/dishes/mysore-masala-dosa.jpg')
    expect(dishPhotoFor('Paneer Tikka Salad')).toBe('/images/dishes/paneer-tikka-salad.jpg')
    expect(dishPhotoFor('Sprouts Chaat')).toBe('/images/dishes/sprouts-chaat.jpg')
    expect(dishPhotoFor('Veg Thali (Coastal)')).toBe('/images/dishes/veg-thali-coastal.jpg')
  })

  it('does not fuzzy match unknown dish names or lookalike strings', () => {
    expect(dishPhotoFor('paneer tikka salad')).toBeNull()
    expect(dishPhotoFor('paneer biryani')).toBeNull()
    expect(dishPhotoFor('toString')).toBeNull()
  })
})
