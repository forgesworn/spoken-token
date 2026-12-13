import { expect, it } from 'vitest'
import { createHash } from 'node:crypto'
import { deriveDirectionalPair, verifyDirectionalPair } from './index.js'
import { WORDLIST as spanish } from './es-v1.js'
import { WORDLIST as french } from './fr-v1.js'

for (const [name, list, hash] of [
  ['es-v1', spanish, '9853830bbcfccfaa4f9185af63bbdfdff9c8f57aa61e14b60e19abd93cdb9166'],
  ['fr-v1', french, 'a987d13c85916835e44001998f43aa71e1be667bd16fa868823ed7adbaf630ef'],
] as const) {
  it(name + ' is immutable, unique, NFC and round-trips two-word calls', () => {
    expect(list).toHaveLength(2048)
    expect(new Set(list).size).toBe(2048)
    expect(Object.isFrozen(list)).toBe(true)
    expect(list.every(w => /^\p{Letter}+$/u.test(w) && w.toLowerCase().normalize('NFC') === w)).toBe(true)
    expect(createHash('sha256').update(list.join('\n')).digest('hex')).toBe(hash)
    const key = '01'.repeat(32)
    const roles: [string, string] = ['a', 'b']
    const encoding = {format: 'words', count:2, wordlist:list} as const
    const heard = deriveDirectionalPair(key, name, roles, 0, encoding).a
    expect(verifyDirectionalPair(key,name,roles,0,heard.toUpperCase(),{encoding,expectedRole:'a'}).status).toBe('valid')
  })
}
