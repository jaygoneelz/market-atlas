import { describe, expect, it } from 'vitest'
import { parseCsv, readCustomerList } from './csv'

describe('parseCsv', () => {
  it('handles quotes, escaped quotes, embedded commas and newlines, CRLF and a BOM', () => {
    const text = '\uFEFFCompany,Postcode\r\n"Smith, Jones & Co","LS2 7AA"\r\n"The ""Best"" Builders",\n"Multi\nline",M1 1AE\n'
    expect(parseCsv(text)).toEqual([['Company', 'Postcode'], ['Smith, Jones & Co', 'LS2 7AA'], ['The "Best" Builders', ''], ['Multi\nline', 'M1 1AE']])
  })
})

describe('readCustomerList', () => {
  it('finds the name and postcode columns by header', () => {
    const list = readCustomerList('Account Name,Owner,Billing Postcode\nAcme Ltd,Sam,LS2 7AA\n,,\nBeta Ltd,Jo,\n')
    expect(list.nameColumn).toBe('Account Name')
    expect(list.postcodeColumn).toBe('Billing Postcode')
    expect(list.rows).toEqual([{ name: 'Acme Ltd', postcode: 'LS2 7AA' }, { name: 'Beta Ltd', postcode: null }])
  })
  it('explains a missing name column', () => {
    expect(() => readCustomerList('Foo,Bar\n1,2\n')).toThrow(/company name column/)
  })
})
