/**
 * test_mesh.mjs — controleert de triangulatie op echte 3D BAG-panden.
 *
 *   node test_mesh.mjs
 *
 * De maatstaf: de driehoeken van een vlak moeten samen precies het vlak zijn.
 * Wijkt de totale driehoeksoppervlakte af van de oppervlakte van de ring, dan
 * zijn er driehoeken bijgekomen die er niet horen — precies wat je ziet als
 * puntige lamen en schuine vlakken die buiten het gebouw steken.
 */
import earcut from 'earcut'
import { newell, trianguleer, vlakkenVan, naarLokaal } from './bag3d_mesh.mjs'

const BAG3D = 'https://api.3dbag.nl/collections/pand/items'
const BBOX = process.env.BBOX || '154700,462200,154900,462400' // Utrecht

const j = async (url) => {
  const r = await fetch(url, { headers: { Accept: 'application/geo+json' } })
  if (!r.ok) throw new Error(`${r.status}`)
  return r.json()
}

const normaalVanDriehoek = (p0, p1, p2) => {
  const e1 = [p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]]
  const e2 = [p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]]
  return [
    e1[1] * e2[2] - e1[2] * e2[1],
    e1[2] * e2[0] - e1[0] * e2[2],
    e1[0] * e2[1] - e1[1] * e2[0]
  ]
}

const oppervlakteVanDriehoek = (p0, p1, p2) => {
  const e1 = [p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]]
  const e2 = [p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]]
  const n = [
    e1[1] * e2[2] - e1[2] * e2[1],
    e1[2] * e2[0] - e1[0] * e2[2],
    e1[0] * e2[1] - e1[1] * e2[0]
  ]
  return Math.hypot(n[0], n[1], n[2]) / 2
}

const data = await j(`${BAG3D}?bbox=${BBOX}&limit=20`)
const transform = data.metadata?.transform
if (!transform) throw new Error('geen transform in het antwoord')

let vlakkenTotaal = 0
let kapot = 0
let omgeklapt = 0
let vlakkenMetOmgeklapte = 0
let ergste = 0
const voorbeelden = []

for (const feature of data.features) {
  const lokaal = naarLokaal(feature, transform)
  for (const ring of vlakkenVan(feature)) {
    vlakkenTotaal++
    const punten = ring.map((i) => lokaal[i])

    // De oppervlakte van het vlak zelf, via Newell.
    const n = newell(punten)
    const oppRing = Math.hypot(n[0], n[1], n[2]) / 2
    if (oppRing < 1e-6) continue

    const driehoeken = trianguleer(ring, lokaal, earcut)
    let oppDriehoeken = 0
    let hierOmgeklapt = 0
    for (let k = 0; k < driehoeken.length; k += 3) {
      const a = lokaal[ring[driehoeken[k]]]
      const b = lokaal[ring[driehoeken[k + 1]]]
      const c = lokaal[ring[driehoeken[k + 2]]]
      oppDriehoeken += oppervlakteVanDriehoek(a, b, c)
      // Staat deze driehoek de andere kant op dan het vlak zelf?
      const dn = normaalVanDriehoek(a, b, c)
      if (dn[0] * n[0] + dn[1] * n[1] + dn[2] * n[2] < 0) { omgeklapt++; hierOmgeklapt++ }
    }
    if (hierOmgeklapt) vlakkenMetOmgeklapte++

    const afwijking = Math.abs(oppDriehoeken - oppRing) / oppRing
    if (afwijking > ergste) ergste = afwijking
    if (afwijking > 0.02) {
      kapot++
      if (voorbeelden.length < 5) {
        voorbeelden.push(
          `  ring van ${ring.length} punten: vlak ${oppRing.toFixed(2)} m², ` +
          `driehoeken ${oppDriehoeken.toFixed(2)} m² (${(afwijking * 100).toFixed(1)}% te veel)`
        )
      }
    }
  }
}

console.log(`panden: ${data.features.length} | vlakken: ${vlakkenTotaal}`)
console.log(`grootste afwijking: ${(ergste * 100).toFixed(1)}%`)
console.log(`omgeklapte driehoeken: ${omgeklapt} (in ${vlakkenMetOmgeklapte} van ${vlakkenTotaal} vlakken)`)
for (const v of voorbeelden) console.log(v)
console.log()
if (kapot) {
  console.log(`RESULTAAT: ${kapot} van ${vlakkenTotaal} vlakken trianguleren fout`)
  process.exit(1)
}
console.log(`RESULTAAT: alle ${vlakkenTotaal} vlakken kloppen`)
