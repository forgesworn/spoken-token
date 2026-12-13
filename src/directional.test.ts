import { describe, expect, it } from 'vitest'
import { deriveDirectionalPair, deriveToken, verifyDirectionalPair, estimateVerificationRisk } from './index.js'

const secret = '00'.repeat(31) + '01'
const roles: [string, string] = ['caller', 'agent']
const encoding = { format: 'words', count: 2 } as const
const options = { expectedRole: 'caller', encoding, tolerance: 1 }
const pair = (c: number) => deriveDirectionalPair(secret, 'aviva', roles, c, encoding)
const verify = (c: number, input: string) => verifyDirectionalPair(secret, 'aviva', roles, c, input, options).status

describe('directional verification', () => {
  it('normalises, checks the specified role and rejects plain and identity-bound tokens', () => {
    expect(verify(10, ' ' + pair(10).caller.toUpperCase().replace(' ', '\t  ') + ' ')).toBe('valid')
    expect(verify(10, pair(10).agent)).toBe('invalid')
    expect(verify(10, deriveToken(secret, 'aviva', 10, encoding))).toBe('invalid')
    expect(verify(10, deriveToken(secret, 'aviva', 10, encoding, 'caller'))).toBe('invalid')
    expect(verify(10, pair(10).caller + ' '.repeat(512))).toBe('invalid')
  })
  it('clamps tolerated counters and defaults to exact', () => {
    expect(verify(0, pair(1).caller)).toBe('valid')
    expect(verify(0xffffffff, pair(0xfffffffe).caller)).toBe('valid')
    expect(verify(10, pair(12).caller)).toBe('invalid')
    expect(verifyDirectionalPair(secret, 'aviva', roles, 1, 'inject', { expectedRole: 'caller' })).toEqual({status:'invalid'})
    expect(verifyDirectionalPair(secret, 'aviva', roles, 0, 'inject', { expectedRole: 'caller' })).toEqual({status:'valid'})
  })
  it('refuses ambiguous matches across roles', () => {
    const wordlist = Array(2048).fill('same')
    expect(verifyDirectionalPair(secret, 'aviva', roles, 0, 'same', {
      expectedRole: 'agent', encoding: { format: 'words', wordlist },
    })).toEqual({status:'invalid'})
  })
  it('validates the role, tolerance, labels, secret and counter', () => {
    expect(() => verifyDirectionalPair(secret, 'aviva', roles, 0, 'x', { expectedRole: 'other' })).toThrow(/role/i)
    expect(() => verifyDirectionalPair(secret, 'aviva', roles, 0, 'x', {...options,tolerance:11})).toThrow(RangeError)
    expect(() => verifyDirectionalPair(secret, ' ', roles, 0, 'x', options)).toThrow()
    expect(() => verifyDirectionalPair('ab', 'aviva', roles, 0, 'x', options)).toThrow()
    for (const c of [-1, 1.5, NaN, 0x100000000]) expect(() => verify(c, 'x')).toThrow(RangeError)
  })
  it('retains finite estimates for large output spaces', () => {
    expect(estimateVerificationRisk({encoding:{format:'hex',length:64}}).effectiveBits).toBe(256)
  })
})
