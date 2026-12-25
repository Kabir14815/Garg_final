import { GST_RATE } from '../data/shopData'

export function rateForProduct(product, rates) {
  if (product.metalRate != null && product.metalRate > 0) return product.metalRate
  const category = (product.category || '').toLowerCase()
  if (category === 'gold' && product.purity === '24K') return rates.gold24k
  if (category === 'gold' && product.purity === '22K') return rates.gold22k
  if (category === 'gold' && product.purity === '18K') return Math.round(rates.gold22k * 0.83)
  if (category === 'gold' && product.purity === '14K') return Math.round(rates.gold24k * (14 / 24))
  if (category === 'gold') return rates.gold22k
  if (category === 'silver') return rates.silver
  if (category === 'diamond') return rates.diamondIndex
  if (category === 'bronze') return rates.bronze || 0
  return 0
}

export function metalValueFor(product, rates) {
  const rate = rateForProduct(product, rates)
  if ((product.category || '').toLowerCase() === 'diamond') {
    return (Number(product.diamondWeight) || 0) * rate
  }
  return (Number(product.weight) || 0) * rate
}

export function hasMakingPercent(product) {
  return product.makingChargesPercent != null && product.makingChargesPercent !== ''
}

/** Rupee making charge. Percent products follow the current metal value. */
export function makingAmount(product, rates) {
  if (hasMakingPercent(product)) {
    return metalValueFor(product, rates) * (Number(product.makingChargesPercent) / 100)
  }
  return Number(product.makingCharges) || 0
}

export function calcPrice(product, rates) {
  const rate = rateForProduct(product, rates)
  const metalValue = metalValueFor(product, rates)
  const making = makingAmount(product, rates)
  const beforeGst = metalValue + making
  const gst = beforeGst * GST_RATE
  return {
    ratePerGram: rate,
    metalValue: Math.round(metalValue),
    makingCharges: Math.round(making),
    makingPercent: hasMakingPercent(product) ? Number(product.makingChargesPercent) : null,
    gst: Math.round(gst),
    final: Math.round(beforeGst + gst),
  }
}

/** Percent to show in the admin form. Legacy rupee charges are converted at today's rate. */
export function makingPercentForForm(product, rates) {
  if (hasMakingPercent(product)) return product.makingChargesPercent
  const metal = metalValueFor(product, rates)
  const rupees = Number(product.makingCharges) || 0
  if (metal <= 0) return rupees ? '' : 0
  return Math.round((rupees / metal) * 10000) / 100
}
