/**
 * bag3d_mesh.mjs — CityJSONFeature (3D BAG, LOD2.2) -> driehoeken.
 *
 * Staat los van index.html zodat een Node-test dezelfde code kan natrekken met
 * echte panden (zie test_mesh.mjs). Geen browser-API's in dit bestand.
 */

export const DAK = [0.78, 0.26, 0.05]
export const GEVEL = [0.8, 0.84, 0.88]
export const GROND = [0.58, 0.64, 0.72]

/** Newell: normaal van een ring. De richting volgt de winding van de ring. */
export function newell(ring) {
  const n = [0, 0, 0]
  for (let i = 0; i < ring.length; i++) {
    const a = ring[i]
    const b = ring[(i + 1) % ring.length]
    n[0] += (a[1] - b[1]) * (a[2] + b[2])
    n[1] += (a[2] - b[2]) * (a[0] + b[0])
    n[2] += (a[0] - b[0]) * (a[1] + b[1])
  }
  return n
}

/** Normaal van een driehoek (niet genormaliseerd). */
export function normaalVan(p0, p1, p2) {
  const e1 = [p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]]
  const e2 = [p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]]
  return [
    e1[1] * e2[2] - e1[2] * e2[1],
    e1[2] * e2[0] - e1[0] * e2[2],
    e1[0] * e2[1] - e1[1] * e2[0]
  ]
}

/**
 * Driehoekt een vlak. Laat de as weg die het meest loodrecht op het vlak staat.
 *
 * Twee dingen die er echt toe doen, en die beide met de winding te maken hebben:
 *
 * 1. earcut verwacht de buitenring TEGEN de klok in. Projecteert de ring met de
 *    klok mee, dan spiegelen we de tweede as: dat draait de ring om zonder de
 *    puntvolgorde te veranderen. Zonder dit levert earcut driehoeken die de
 *    andere kant op kijken.
 * 2. Daarna trekken we de winding per DRIEHOEK gelijk met de normaal van het
 *    vlak. Per driehoek en niet per vlak: de vlakken van de 3D BAG zijn vaak
 *    niet perfect planair, en dan zou één correctie voor het hele vlak een deel
 *    van de driehoeken de verkeerde kant op laten kijken.
 */
export function trianguleer(ring, vertices, earcut) {
  const punten = ring.map((i) => vertices[i])
  const n = newell(punten)
  const [ax, ay, az] = n.map(Math.abs)
  let u = 0
  let v = 1
  if (ax >= ay && ax >= az) {
    u = 1
    v = 2
  } else if (ay >= ax && ay >= az) {
    u = 0
    v = 2
  }

  let opp2d = 0
  for (let i = 0; i < punten.length; i++) {
    const a = punten[i]
    const b = punten[(i + 1) % punten.length]
    opp2d += a[u] * b[v] - b[u] * a[v]
  }
  const spiegel = opp2d < 0 ? -1 : 1

  const plat = []
  for (const p of punten) plat.push(p[u], p[v] * spiegel)
  const driehoeken = earcut(plat, null, 2)

  for (let i = 0; i < driehoeken.length; i += 3) {
    const dn = normaalVan(punten[driehoeken[i]], punten[driehoeken[i + 1]], punten[driehoeken[i + 2]])
    if (dn[0] * n[0] + dn[1] * n[1] + dn[2] * n[2] < 0) {
      const wissel = driehoeken[i + 1]
      driehoeken[i + 1] = driehoeken[i + 2]
      driehoeken[i + 2] = wissel
    }
  }
  return driehoeken
}

/** Soort vlak uit de richting van de normaal (y is hoogte in het lokale stelsel). */
export function soortVan(n) {
  if (Math.abs(n[1]) > Math.abs(n[0]) + Math.abs(n[2])) return n[1] > 0 ? 'dak' : 'grond'
  return 'gevel'
}

/** De LOD2.2-vlakken van één feature, als ringen met indices naar feature.vertices. */
export function vlakkenVan(feature) {
  const uitkomst = []
  for (const object of Object.values(feature.CityObjects ?? {})) {
    if (object.type !== 'Building' && object.type !== 'BuildingPart') continue
    for (const g of object.geometry ?? []) {
      if (String(g.lod) !== '2.2') continue
      const vlakken = g.type === 'Solid' ? (g.boundaries?.[0] ?? []) : (g.boundaries ?? [])
      for (const vlak of vlakken) {
        const ring = vlak?.[0]
        if (Array.isArray(ring) && ring.length >= 3) uitkomst.push(ring)
      }
    }
  }
  return uitkomst
}

/** Decodeert de vertices naar meters en zet ze om naar het lokale assenstelsel. */
export function naarLokaal(feature, transform) {
  const [sx, sy, sz] = transform.scale
  const [tx, ty, tz] = transform.translate
  const rd = feature.vertices.map((v) => [v[0] * sx + tx, v[1] * sy + ty, v[2] * sz + tz])
  const xs = rd.map((v) => v[0])
  const ys = rd.map((v) => v[1])
  const zs = rd.map((v) => v[2])
  const cx = (Math.min(...xs) + Math.max(...xs)) / 2
  const cy = (Math.min(...ys) + Math.max(...ys)) / 2
  const bodem = Math.min(...zs)
  // RD: x = oost, y = noord, z = hoogte. three.js heeft y als hoogte.
  return rd.map((v) => [v[0] - cx, v[2] - bodem, cy - v[1]])
}

/**
 * Bouwt de volledige mesh: posities en kleuren per driehoek.
 * @returns { posities, kleuren, aantalVlakken }
 */
export function bouwMesh(features, transform, earcut) {
  const posities = []
  const kleuren = []
  let aantalVlakken = 0

  for (const feature of features) {
    const lokaal = naarLokaal(feature, transform)
    for (const ring of vlakkenVan(feature)) {
      const n = newell(ring.map((i) => lokaal[i]))
      const kleur = soortVan(n) === 'dak' ? DAK : soortVan(n) === 'grond' ? GROND : GEVEL
      const driehoeken = trianguleer(ring, lokaal, earcut)
      for (const idx of driehoeken) {
        const v = lokaal[ring[idx]]
        posities.push(v[0], v[1], v[2])
        kleuren.push(kleur[0], kleur[1], kleur[2])
      }
      aantalVlakken++
    }
  }
  return { posities, kleuren, aantalVlakken }
}
