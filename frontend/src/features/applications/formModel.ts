import type { FieldIssue } from '../../api/client'
import type {
  ApplicantCategory,
  ApplicationDetail,
  ApplicationInput,
  Purpose,
  Relationship,
} from '../../types/api'
import { parseWholeNumber, toLatinDigits } from '../../utils/numbers'

export interface MemberForm {
  key: string
  name: string
  relationship: Relationship | ''
  occupation: string
  annual_income: string
  income_source: string
}

/** Form values are text while they are typed. */
export interface ApplicationForm {
  applicant_name: string
  applicant_address: string
  village: string
  taluka: string
  district: string
  income_year: string
  annual_family_income: string
  family_size: string
  purpose: Purpose | ''
  purpose_details: string
  applicant_category: ApplicantCategory | ''
  applicant_is_minor: boolean
  payment_reference: string
  family_members: MemberForm[]
}

/** Field path, such as "family_members.0.name", to a key under "validation". */
export type FormErrors = Record<string, string>

export function newMember(relationship: Relationship | '' = ''): MemberForm {
  return {
    key: crypto.randomUUID(),
    name: '',
    relationship,
    occupation: '',
    annual_income: '0',
    income_source: '',
  }
}

export const emptyForm = (): ApplicationForm => ({
  applicant_name: '',
  applicant_address: '',
  village: '',
  taluka: '',
  district: '',
  income_year: '',
  annual_family_income: '',
  family_size: '',
  purpose: '',
  purpose_details: '',
  applicant_category: '',
  applicant_is_minor: false,
  payment_reference: '',
  family_members: [newMember('self')],
})

export const formFrom = (a: ApplicationDetail): ApplicationForm => ({
  applicant_name: a.applicant_name,
  applicant_address: a.applicant_address,
  village: a.village,
  taluka: a.taluka,
  district: a.district,
  income_year: a.income_year,
  annual_family_income: String(a.annual_family_income),
  family_size: String(a.family_size),
  purpose: a.purpose,
  purpose_details: a.purpose_details ?? '',
  applicant_category: a.applicant_category,
  applicant_is_minor: a.applicant_is_minor,
  payment_reference: a.payment_reference ?? '',
  family_members: a.family_members.map((m) => ({
    key: String(m.id),
    name: m.name,
    relationship: m.relationship,
    occupation: m.occupation ?? '',
    annual_income: String(m.annual_income),
    income_source: m.income_source ?? '',
  })),
})

const optional = (text: string) => text.trim() || null

/** Checks the form and converts it to a request. The backend repeats every check. */
export function readForm(form: ApplicationForm): { errors: FormErrors; input: ApplicationInput } {
  const errors: FormErrors = {}
  for (const name of [
    'applicant_name',
    'applicant_address',
    'village',
    'taluka',
    'district',
    'purpose',
    'applicant_category',
  ] as const) {
    if (!form[name].trim()) errors[name] = 'required'
  }
  const year = toLatinDigits(form.income_year.trim())
  const years = /^(20\d{2})-(\d{2})$/.exec(year)
  if (!years || (Number(years[1]) + 1) % 100 !== Number(years[2])) errors.income_year = 'income_year'
  const income = parseWholeNumber(form.annual_family_income)
  if (income === null) errors.annual_family_income = 'number'
  const size = parseWholeNumber(form.family_size)
  if (size === null || size < 1 || size > 50) errors.family_size = 'family_size'

  const members = form.family_members.map((member, index) => {
    const path = `family_members.${index}`
    const memberIncome = parseWholeNumber(member.annual_income)
    if (!member.name.trim()) errors[`${path}.name`] = 'required'
    if (!member.relationship) errors[`${path}.relationship`] = 'required'
    if (memberIncome === null) errors[`${path}.annual_income`] = 'number'
    return {
      name: member.name.trim(),
      relationship: member.relationship as Relationship,
      occupation: optional(member.occupation),
      annual_income: memberIncome ?? 0,
      income_source: optional(member.income_source),
    }
  })
  return {
    errors,
    input: {
      applicant_name: form.applicant_name.trim(),
      applicant_address: form.applicant_address.trim(),
      village: form.village.trim(),
      taluka: form.taluka.trim(),
      district: form.district.trim(),
      income_year: year,
      annual_family_income: income ?? 0,
      family_size: size ?? 1,
      purpose: form.purpose as Purpose,
      purpose_details: optional(form.purpose_details),
      applicant_category: form.applicant_category as ApplicantCategory,
      applicant_is_minor: form.applicant_is_minor,
      payment_reference: optional(form.payment_reference),
      family_members: members,
    },
  }
}

/** Errors found by the backend, attached to the same fields. */
export function serverErrors(issues: FieldIssue[]): FormErrors {
  const errors: FormErrors = {}
  for (const { field, type } of issues) {
    if (!field) continue
    errors[field.replace(/^changes\./, '')] =
      type === 'string_too_long' ? 'too_long' : type === 'string_too_short' ? 'required' : 'invalid'
  }
  return errors
}
