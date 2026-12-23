import { describe, expect, it } from 'vitest'

import { emptyForm, formFrom, newMember, readForm, serverErrors } from '../features/applications/formModel'
import { detail } from '../test/fixtures'
import { clearDrafts, readDraft, writeDraft } from './drafts'
import { parseWholeNumber } from './numbers'

describe('parseWholeNumber', () => {
  it.each([
    ['150000', 150000],
    ['1,50,000', 150000],
    ['१,५०,०००', 150000],
    ['₹ 0', 0],
    ['', null],
    ['-5', null],
    ['12.5', null],
    ['abc', null],
  ])('reads %s', (text, expected) => expect(parseWholeNumber(text)).toBe(expected))
})

describe('drafts', () => {
  it('are kept until cleared', () => {
    writeDraft('1.forward', 'शेरा')
    sessionStorage.setItem('other', 'x')
    expect(readDraft('1.forward')).toBe('शेरा')
    clearDrafts()
    expect(readDraft('1.forward')).toBe('')
    expect(sessionStorage.getItem('other')).toBe('x')
  })
})

describe('application form', () => {
  it('reports every missing field', () => {
    const { errors } = readForm(emptyForm())
    expect(Object.keys(errors).sort()).toEqual([
      'annual_family_income',
      'applicant_address',
      'applicant_category',
      'applicant_name',
      'district',
      'family_members.0.name',
      'family_size',
      'income_year',
      'purpose',
      'taluka',
      'village',
    ])
  })

  it('round-trips an application', () => {
    const application = detail()
    const { errors, input } = readForm(formFrom(application))
    expect(errors).toEqual({})
    expect(input.annual_family_income).toBe(150000)
    expect(input.family_members).toEqual(application.family_members.map(({ id: _, ...m }) => m))
  })

  it('accepts Devanagari digits', () => {
    const form = { ...formFrom(detail()), income_year: '२०२५-२६', family_size: '२' }
    const { errors, input } = readForm(form)
    expect(errors).toEqual({})
    expect(input).toMatchObject({ income_year: '2025-26', family_size: 2 })
  })

  it('checks income years and each family member', () => {
    const form = {
      ...formFrom(detail()),
      income_year: '2025-27',
      family_members: [newMember('self'), { ...newMember(), name: 'x', annual_income: '-1' }],
    }
    expect(readForm(form).errors).toEqual({
      income_year: 'income_year',
      'family_members.0.name': 'required',
      'family_members.1.relationship': 'required',
      'family_members.1.annual_income': 'number',
    })
  })

  it('places backend errors on their fields', () => {
    expect(
      serverErrors([
        { field: 'changes.village', type: 'string_too_long' },
        { field: 'family_members.0.name', type: 'string_too_short' },
      ]),
    ).toEqual({ village: 'too_long', 'family_members.0.name': 'required' })
  })
})
