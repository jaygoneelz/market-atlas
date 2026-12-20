import { describe, expect, it } from 'vitest'
import fixture from './parity.fixture.json'
import { confidence, jaroWinkler, matchList, nameSimilarity, normaliseName, normalisePostcode, postcodeScore, tokenSetRatio } from './match'

describe('parity with the Python matcher', () => {
  for (const [raw, expected] of Object.entries(fixture.normalise)) {
    it(`normalises ${raw}`, () => expect(normaliseName(raw)).toBe(expected))
  }
  for (const p of fixture.pairs) {
    it(`scores ${p.a} vs ${p.b}`, () => {
      expect(nameSimilarity(normaliseName(p.a), normaliseName(p.b))).toBeCloseTo(p.name, 5)
      expect(confidence(normaliseName(p.a), normaliseName(p.b), p.pa, p.pb)).toBeCloseTo(p.conf, 4)
    })
  }
})

describe('string measures', () => {
  it('token set ratio treats a subset as identical', () => {
    expect(tokenSetRatio('willmott dixon', 'willmott dixon construction')).toBe(100)
    expect(tokenSetRatio('', 'x')).toBe(0)
  })
  it('jaro-winkler matches known values', () => {
    expect(jaroWinkler('martha', 'marhta')).toBeCloseTo(0.9611, 4)
    expect(jaroWinkler('abc', 'xyz')).toBe(0)
  })
  it('postcode levels', () => {
    expect(postcodeScore('CF37 5YR', 'CF38 1AA')).toBe(0.3)
    expect(postcodeScore('M5 3YW', 'ME5 1AA')).toBe(0)
    expect(normalisePostcode('ls27aa')).toBe('LS2 7AA')
    expect(normalisePostcode('nope')).toBeNull()
  })
})

describe('matchList', () => {
  const winners = [
    { id: '1', name: 'HARTLEY ROOFING LIMITED', postcode: 'LS2 7AA' },
    { id: '2', name: 'NORTHGATE PLUMBING LTD', postcode: 'M1 1AE' },
    { id: '3', name: 'TWIN BUILDERS LIMITED', postcode: 'B1 1AA' },
    { id: '4', name: 'TWIN BUILDERS LTD', postcode: 'B1 1AA' },
  ]
  it('bands matches like the pipeline does', () => {
    const r = matchList(
      [{ name: 'Hartley Roofing Ltd', postcode: 'LS2 7AA' }, { name: 'Hartly Roofing' }, { name: 'Completely Different Co', postcode: 'EX1 1AA' }, { name: 'Twin Builders', postcode: 'B1 1AA' }, { name: '' }],
      winners,
    )
    expect(r.map((m) => [m.band, m.best?.id ?? null])).toEqual([['auto', '1'], ['review', '1'], ['no_match', null], ['review', '3'], ['no_match', null]])
  })
})
