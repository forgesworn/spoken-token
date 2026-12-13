import { describe, expect, it } from 'vitest'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { deriveToken, deriveDirectionalPair, verifyDirectionalPair, verifyToken, WORDLIST } from './index.js'

const read = (path: string) => readFileSync(new URL('../conformance/' + path, import.meta.url), 'utf8')

describe.each(['vectors.json', 'signet-invite.json', 'signet-channel.json'])('Spoken Token v2 interoperability · %s', file => {
  const suite = JSON.parse(read(file))
  it('freezes en-v1 in order and without a trailing newline', () => {
    const list = read('en-v1.txt')
    expect(list).toBe(WORDLIST.join('\n'))
    expect(createHash('sha256').update(list).digest('hex')).toBe(suite.sha256)
  })
  for (const v of suite.cases) {
    it(v.id, () => {
      const { context, counter, identity, encoding, expected, roles, speaker } = v
      const args = [suite.secret, context] as const
      if (roles) {
        const pair = deriveDirectionalPair(...args, roles, counter, encoding)
        expect(pair).toEqual(expected)
        for (const check of v.checks) {
          const result = verifyDirectionalPair(...args, roles, check.counter, check.input,
            { expectedRole: speaker, tolerance: check.tolerance, encoding })
          expect(result.status).toBe(check.status)
        }
      } else {
        expect(deriveToken(...args, counter, encoding, identity)).toBe(expected)
        for (const check of v.checks) {
          const result = verifyToken(...args, check.counter, check.input,
            identity ? [identity] : undefined, { encoding, tolerance: check.tolerance,
              identityMode: identity ? 'identity-only' : 'with-group-fallback' })
          expect(result.status).toBe(check.status)
        }
      }
    })
  }
})
