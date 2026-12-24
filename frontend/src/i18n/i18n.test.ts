import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'

import { describe, expect, it } from 'vitest'

import en from './en.json'
import mr from './mr.json'

type Tree = { [key: string]: string | Tree }

function flatten(tree: Tree, prefix = ''): Map<string, string> {
  return new Map(
    Object.entries(tree).flatMap(([key, value]) =>
      typeof value === 'string'
        ? [[prefix + key, value] as [string, string]]
        : [...flatten(value, `${prefix}${key}.`)],
    ),
  )
}

const english = flatten(en)
const marathi = flatten(mr)

function sources(folder: string): string[] {
  return readdirSync(folder).flatMap((name) => {
    const path = join(folder, name)
    if (statSync(path).isDirectory()) return name === 'test' ? [] : sources(path)
    return /\.tsx?$/.test(name) && !name.includes('.test.') ? [path] : []
  })
}

describe('translations', () => {
  it('have the same keys in both languages', () => {
    expect([...marathi.keys()].sort()).toEqual([...english.keys()].sort())
  })

  it('use the same placeholders and are never empty', () => {
    const placeholders = (text = '') => (text.match(/{{\w+}}/g) ?? []).sort()
    for (const [key, text] of english) {
      expect(text.trim(), key).not.toBe('')
      expect(marathi.get(key)!.trim(), key).not.toBe('')
      expect(placeholders(marathi.get(key)), key).toEqual(placeholders(text))
    }
  })

  it('are in Marathi script, apart from symbols', () => {
    const untranslated = [...marathi].filter(([, text]) => !/[\u0900-\u097f]/.test(text))
    expect(untranslated.map(([key]) => key)).toEqual(['history.statusChange'])
  })

  it('exist for every key written in the code', () => {
    for (const path of sources('src')) {
      const code = readFileSync(path, 'utf8')
      for (const [, key] of code.matchAll(/\bt\('([\w.]+)'/g)) {
        expect(english.has(key!) || english.has(`${key}_one`), `${key} in ${path}`).toBe(true)
      }
    }
  })

  it('are used instead of text written directly in components', () => {
    for (const path of sources('src').filter((p) => p.endsWith('.tsx'))) {
      const code = readFileSync(path, 'utf8')
      const text = [...code.matchAll(/>\s*([A-Z][a-z]+(?: [a-z]+)*[.!?]?)\s*<\//g)].map((m) => m[1])
      expect(text, path).toEqual([])
      expect(code.match(/(?:aria-label|placeholder|title)="[A-Za-z]/g), path).toBeNull()
    }
  })

  it('cover every identifier the backend can send', () => {
    const python = (file: string) => readFileSync(`../backend/app/${file}`, 'utf8')
    const enums = python('models/enums.py')
    const values = (name: string) => {
      const body = enums.split(`class ${name}(StrEnum):`)[1]!.split('\nclass ')[0]!
      return [...body.matchAll(/^ {4}[A-Z_]+ = "(\w+)"/gm)].map((m) => m[1]!)
    }
    const groups: [string, string][] = [
      ['Role', 'role'],
      ['Status', 'status'],
      ['Purpose', 'purpose'],
      ['ApplicantCategory', 'applicantCategory'],
      ['Relationship', 'relationship'],
      ['DocumentCategory', 'documentCategory'],
      ['VerificationStatus', 'verification'],
      ['EventAction', 'event'],
      ['FallbackReason', 'ai.fallback'],
      ['FindingType', 'ai.type'],
      ['Severity', 'ai.severity'],
      ['FeedbackDecision', 'ai.decision'],
      ['FeedbackDecision', 'ai.rateAs'],
    ]
    for (const [name, prefix] of groups) {
      expect(values(name).length).toBeGreaterThan(2)
      for (const value of values(name)) expect(english.has(`${prefix}.${value}`), value).toBe(true)
    }
    const checklist = python('schemas/settings.py').split('def _default_checklist')[1]!.split('class ')[0]!
    const types = [...checklist.matchAll(/"([a-z0-9_ ]+)"/g)].flatMap((m) => m[1]!.trim().split(' '))
    expect(types.length).toBeGreaterThan(25)
    for (const type of types) expect(english.has(`documentType.${type}`), type).toBe(true)

    const files = [
      'utils/errors.py',
      'middleware/origin.py',
      'api/health.py',
      ...['access', 'ai_reviews', 'auth', 'documents', 'workflow'].map((f) => `services/${f}.py`),
    ]
    const codes = files.flatMap((f) =>
      [...python(f).matchAll(/"([A-Z]+(?:_[A-Z]+)+)"/g)].map((m) => m[1]!),
    )
    expect(codes.length).toBeGreaterThan(12)
    for (const code of codes.filter((c) => c !== 'HTTP_ERROR')) {
      expect(english.has(`error.${code}`), code).toBe(true)
    }
  })
})
