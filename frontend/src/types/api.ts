/** Shapes returned by the backend. Values are identifiers; labels come from i18n. */

export type Role = 'clerk' | 'reviewer' | 'officer'
export type Status =
  | 'submitted'
  | 'clerk_review'
  | 'reviewer_review'
  | 'final_review'
  | 'returned'
  | 'resubmitted'
  | 'approved'
  | 'rejected'
export type Stage = 'clerk' | 'reviewer' | 'officer' | 'applicant' | 'closed'
export type Priority = 'overdue' | 'due_soon' | 'normal' | 'closed'
export type WorkflowAction =
  | 'start_review'
  | 'forward'
  | 'return'
  | 'resubmit'
  | 'approve'
  | 'reject'
export type AllowedAction = WorkflowAction | 'edit' | 'upload_document' | 'verify_document' | 'use_ai'
export type DocumentCategory =
  | 'identity_proof'
  | 'address_proof'
  | 'income_proof'
  | 'age_proof'
  | 'self_declaration'
  | 'additional'
export type VerificationStatus =
  | 'pending'
  | 'verified'
  | 'invalid'
  | 'requires_clarification'
  | 'not_applicable'
export type EventCategory = 'workflow' | 'record' | 'document' | 'ai'

export const PURPOSES = ['education', 'scholarship', 'medical', 'government_scheme', 'other'] as const
export const APPLICANT_CATEGORIES = [
  'salaried',
  'pensioner',
  'landowner',
  'self_employed',
  'daily_wage',
  'other',
] as const
export const RELATIONSHIPS = [
  'self',
  'spouse',
  'father',
  'mother',
  'son',
  'daughter',
  'brother',
  'sister',
  'other',
] as const
export type Purpose = (typeof PURPOSES)[number]
export type ApplicantCategory = (typeof APPLICANT_CATEGORIES)[number]
export type Relationship = (typeof RELATIONSHIPS)[number]

export interface Officer {
  id: number
  name: string
  name_mr: string | null
  role: Role
}

export interface User extends Officer {
  email: string
  is_active: boolean
}

export interface ApplicationSummary {
  id: number
  reference_number: string
  applicant_name: string
  village: string
  taluka: string
  purpose: Purpose
  annual_family_income: number
  status: Status
  stage: Stage
  priority: Priority
  submitted_at: string
  due_at: string
  decided_at: string | null
  days_pending: number
  assigned_to: Officer | null
  last_remarks: string | null
}

export interface ApplicationPage {
  items: ApplicationSummary[]
  total: number
  page: number
  page_size: number
}

export interface FamilyMemberInput {
  name: string
  relationship: Relationship
  occupation: string | null
  annual_income: number
  income_source: string | null
}

export interface FamilyMember extends FamilyMemberInput {
  id: number
}

export interface DocumentRecord {
  id: number
  application_id: number
  category: DocumentCategory
  document_type: string | null
  file_name: string | null
  mime_type: string | null
  size_bytes: number | null
  has_file: boolean
  is_current: boolean
  verification_status: VerificationStatus
  remarks: string | null
  uploaded_at: string | null
  verified_by: Officer | null
  verified_at: string | null
}

export interface ChecklistItem {
  category: DocumentCategory
  required: boolean
  state: 'missing' | 'unresolved' | 'resolved'
  accepted_types: string[]
  documents: DocumentRecord[]
}

export interface Correction {
  id: number
  returned_from: Status
  correction_reason: string
  requested_by: Officer
  created_at: string
  resubmitted_at: string | null
  resubmission_remarks: string | null
}

export interface ApplicationInput {
  applicant_name: string
  applicant_address: string
  village: string
  taluka: string
  district: string
  income_year: string
  annual_family_income: number
  family_size: number
  purpose: Purpose
  purpose_details: string | null
  applicant_category: ApplicantCategory
  applicant_is_minor: boolean
  payment_reference: string | null
  family_members: FamilyMemberInput[]
}

export interface ApplicationDetail
  extends ApplicationSummary, Omit<ApplicationInput, 'family_members'> {
  version: number
  family_members: FamilyMember[]
  checklist: ChecklistItem[]
  corrections: Correction[]
  allowed_actions: AllowedAction[]
}

export interface HistoryEvent {
  id: number
  category: EventCategory
  action: string
  actor_name: string
  actor_name_mr: string | null
  actor_role: Role
  from_status: Status | null
  to_status: Status
  remarks: string | null
  correction_id: number | null
  details: Record<string, unknown> | null
  created_at: string
}

export interface DashboardSummary {
  office: {
    total: number
    awaiting_correction: number
    approved: number
    rejected: number
    overdue: number
    due_soon: number
  }
  mine: { pending: number; overdue: number; due_soon: number }
}

export interface Metric {
  value: number | null
  sample_size: number
}

export interface ReportMetrics {
  average_processing_days: Metric
  median_processing_days: Metric
  decided_within_deadline_percent: Metric
  average_stage_days: Record<'clerk' | 'reviewer' | 'officer' | 'applicant', Metric>
  returned_percent: Metric
  complete_at_first_submission_percent: Metric
  currently_overdue: number
  ai_findings_confirmed_percent: Metric
  ai_findings_ignored_percent: Metric
}

export const FEEDBACK_DECISIONS = ['accepted', 'ignored', 'overridden'] as const
export type FeedbackDecision = (typeof FEEDBACK_DECISIONS)[number]
export type Severity = 'low' | 'medium' | 'high'

export interface AIFinding {
  id: string
  source: 'rules' | 'ai'
  type: string
  severity: Severity
  message: string
  evidence_reference: string | null
  recommendation: string
  feedback: { decision: FeedbackDecision; remarks: string | null; created_at: string } | null
}

export interface AIReview {
  id: number
  application_id: number
  officer: Officer
  stage: Status
  language: string
  provider: 'groq' | 'rules'
  model: string | null
  fallback_reason: string | null
  outdated: boolean
  created_at: string
  summary: string
  findings: AIFinding[]
  suggested_next_step: string
  draft_remarks: string
  limitations: string[]
  disclaimer: string
}
