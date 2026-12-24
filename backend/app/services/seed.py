"""Synthetic demo data. Every person, address and document here is invented.

Each application is described by what happened to it, and the builder replays those steps. Status,
assignment, corrections, document checks and history therefore always agree with each other.
Dates are relative to today, so overdue and due-soon examples exist whenever data is created.
"""

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy.orm import Session

from app.models import (
    Application,
    ApplicationAssignment,
    ApplicationCorrection,
    Document,
    FamilyMember,
    User,
    WorkflowEvent,
)
from app.models.enums import (
    ApplicantCategory,
    DocumentCategory,
    EventAction,
    EventCategory,
    Purpose,
    Relationship,
    Role,
    Status,
    VerificationStatus,
)
from app.schemas.settings import SystemSettings
from app.security.passwords import hash_password
from app.services import settings as settings_service
from app.services.checklist import required_categories
from app.services.deadline import compute_due_at
from app.utils.pdf import one_page_pdf
from app.utils.time import IST, utc_now

DEMO_PASSWORD = "Demo@12345"
DEMO_USERS = (
    (Role.CLERK, "clerk@sevasetu.demo", "Asha Kamble", "आशा कांबळे"),
    (Role.REVIEWER, "reviewer@sevasetu.demo", "Vijay Deshmukh", "विजय देशमुख"),
    (Role.OFFICER, "officer@sevasetu.demo", "Meera Joshi", "मीरा जोशी"),
)

R, D, A, P = Relationship, DocumentCategory, ApplicantCategory, Purpose

DEFAULT_DOCUMENT_TYPES = {
    D.IDENTITY_PROOF: "voter_id",
    D.ADDRESS_PROOF: "ration_card",
    D.INCOME_PROOF: "circle_officer_report",
    D.SELF_DECLARATION: "self_declaration",
    D.AGE_PROOF: "bonafide_certificate",
    D.ADDITIONAL: "medical_certificate",
}
INCOME_TYPES = {
    A.SALARIED: "form_16",
    A.PENSIONER: "pension_certificate",
    A.LANDOWNER: "talathi_report",
}


@dataclass(frozen=True)
class Step:
    action: EventAction
    days_ago: int
    remarks: str | None = None


def start(days_ago: int) -> Step:
    return Step(EventAction.START_REVIEW, days_ago)


def forward(days_ago: int, remarks: str) -> Step:
    return Step(EventAction.FORWARD, days_ago, remarks)


def send_back(days_ago: int, reason: str) -> Step:
    return Step(EventAction.RETURN, days_ago, reason)


def resubmit(days_ago: int, remarks: str) -> Step:
    return Step(EventAction.RESUBMIT, days_ago, remarks)


def approve(days_ago: int, remarks: str) -> Step:
    return Step(EventAction.APPROVE, days_ago, remarks)


def reject(days_ago: int, reason: str) -> Step:
    return Step(EventAction.REJECT, days_ago, reason)


@dataclass(frozen=True)
class Case:
    name: str
    village: str
    taluka: str
    category: ApplicantCategory
    purpose: Purpose
    # (name, relationship, occupation, annual income, source)
    family: list[tuple[str, Relationship, str, int, str | None]]
    submitted_days_ago: int
    steps: list[Step] = field(default_factory=list)
    declared_income: int | None = None  # defaults to the family total
    missing: tuple[DocumentCategory, ...] = ()
    minor: bool = False
    english: bool = False  # entered in English; the application shows text as it was entered


OK_CLERK = "अर्ज व कागदपत्रे तपासली. माहिती जुळते. पुढील पडताळणीसाठी सादर."
OK_REVIEWER = "लिपिकांचे शेरे व उत्पन्नाचे पुरावे तपासले. अंतिम निर्णयासाठी सादर."
OK_CLERK_EN = "Checked the application and documents. The details match. Sent for second verification."
OK_REVIEWER_EN = "Checked the clerk's remarks and the income evidence. Sent for the final decision."

CASES = [
    # New, not yet opened by the clerk
    Case("सुनीता रमेश पवार", "वाघोली", "हवेली", A.DAILY_WAGE, P.EDUCATION,
         [("सुनीता रमेश पवार", R.SELF, "शेतमजूर", 48000, "मजुरी"),
          ("रमेश पवार", R.SPOUSE, "बांधकाम मजूर", 60000, "मजुरी"),
          ("रोहन पवार", R.SON, "विद्यार्थी", 0, None)], 0),
    Case("इम्रान सलीम शेख", "लोणी काळभोर", "हवेली", A.SELF_EMPLOYED, P.GOVERNMENT_SCHEME,
         [("इम्रान सलीम शेख", R.SELF, "किराणा दुकान", 145000, "व्यवसाय"),
          ("सलमा शेख", R.SPOUSE, "गृहिणी", 0, None)], 2, missing=(D.INCOME_PROOF,)),
    Case("अनिकेत संजय जाधव", "पिरंगुट", "मुळशी", A.OTHER, P.SCHOLARSHIP,
         [("अनिकेत संजय जाधव", R.SELF, "विद्यार्थी", 0, None),
          ("संजय जाधव", R.FATHER, "वाहनचालक", 168000, "वेतन"),
          ("कविता जाधव", R.MOTHER, "शिवणकाम", 36000, "व्यवसाय")], 13,
         minor=True, missing=(D.AGE_PROOF,)),
    # With the clerk
    Case("लक्ष्मी बाळू गायकवाड", "खेड शिवापूर", "हवेली", A.DAILY_WAGE, P.MEDICAL,
         [("लक्ष्मी बाळू गायकवाड", R.SELF, "घरकाम", 54000, "मजुरी"),
          ("बाळू गायकवाड", R.SPOUSE, "आजारी", 0, None)], 18, [start(15)]),
    Case("प्रकाश विठ्ठल मोरे", "पौड", "मुळशी", A.LANDOWNER, P.GOVERNMENT_SCHEME,
         # Declared income is lower than the family total: a discrepancy for officers to notice.
         [("प्रकाश विठ्ठल मोरे", R.SELF, "शेतकरी", 95000, "शेती"),
          ("सागर मोरे", R.SON, "खाजगी नोकरी", 120000, "वेतन")], 5, [start(4)],
         declared_income=95000),
    # Returned earlier, resubmitted, and with the clerk again
    Case("वैशाली नितीन शिंदे", "उरुळी कांचन", "हवेली", A.SALARIED, P.EDUCATION,
         [("वैशाली नितीन शिंदे", R.SELF, "अंगणवाडी सेविका", 120000, "वेतन"),
          ("नितीन शिंदे", R.SPOUSE, "सुरक्षा रक्षक", 144000, "वेतन")], 12,
         [start(11), forward(9, OK_CLERK),
          send_back(7, "फॉर्म १६ अस्पष्ट आहे. कृपया सुवाच्य प्रत सादर करावी."),
          resubmit(2, "अर्जदाराने फॉर्म १६ ची सुवाच्य प्रत सादर केली आहे.")]),
    # With the reviewer
    Case("दत्तात्रय गणपत काळे", "माण", "मुळशी", A.LANDOWNER, P.GOVERNMENT_SCHEME,
         [("दत्तात्रय गणपत काळे", R.SELF, "शेतकरी", 110000, "शेती"),
          ("सुमन काळे", R.SPOUSE, "दुग्धव्यवसाय", 40000, "व्यवसाय")], 20,
         [start(18), forward(14, OK_CLERK)]),
    Case("रेश्मा अशोक साळुंखे", "नऱ्हे", "हवेली", A.SALARIED, P.SCHOLARSHIP,
         [("रेश्मा अशोक साळुंखे", R.SELF, "विद्यार्थिनी", 0, None),
          ("अशोक साळुंखे", R.FATHER, "कारखाना कामगार", 210000, "वेतन")], 14,
         [start(12), forward(8, OK_CLERK)]),
    Case("जॉन अँथनी डिसोझा", "भूगाव", "मुळशी", A.PENSIONER, P.MEDICAL,
         [("जॉन अँथनी डिसोझा", R.SELF, "निवृत्त", 180000, "निवृत्तिवेतन"),
          ("मारिया डिसोझा", R.SPOUSE, "गृहिणी", 0, None)], 6,
         [start(5), forward(3, "वैद्यकीय प्रमाणपत्र उपलब्ध नाही. इतर कागदपत्रे तपासली आहेत.")],
         missing=(D.ADDITIONAL,)),
    # With the final officer
    Case("सविता महादेव चव्हाण", "थेऊर", "हवेली", A.SELF_EMPLOYED, P.GOVERNMENT_SCHEME,
         [("सविता महादेव चव्हाण", R.SELF, "भाजी विक्री", 72000, "व्यवसाय"),
          ("महादेव चव्हाण", R.SPOUSE, "रिक्षाचालक", 96000, "व्यवसाय")], 17,
         [start(16), forward(11, OK_CLERK), forward(6, OK_REVIEWER)]),
    Case("फातिमा युसूफ पठाण", "हिंजवडी", "मुळशी", A.DAILY_WAGE, P.EDUCATION,
         [("फातिमा युसूफ पठाण", R.SELF, "शिवणकाम", 42000, "व्यवसाय"),
          ("युसूफ पठाण", R.SPOUSE, "सुतार", 84000, "मजुरी"),
          ("आयेशा पठाण", R.DAUGHTER, "विद्यार्थिनी", 0, None)], 8,
         [start(7), forward(5, OK_CLERK), forward(2, OK_REVIEWER)]),
    # Returned, waiting for the applicant
    Case("गणेश तुकाराम भोसले", "कोंढवे धावडे", "हवेली", A.SALARIED, P.OTHER,
         [("गणेश तुकाराम भोसले", R.SELF, "लिपिक", 240000, "वेतन")], 9,
         [start(8), send_back(6, "उत्पन्नाचा पुरावा जोडलेला नाही. कृपया सादर करावा.")],
         missing=(D.INCOME_PROOF,)),
    Case("मंगल शिवाजी कदम", "मुठा", "मुळशी", A.LANDOWNER, P.GOVERNMENT_SCHEME,
         [("मंगल शिवाजी कदम", R.SELF, "शेतकरी", 88000, "शेती")], 19,
         [start(17), forward(14, OK_CLERK), forward(10, OK_REVIEWER),
          send_back(7, "तलाठी अहवालातील क्षेत्र व अर्जातील माहिती यात तफावत आहे. खुलासा करावा.")]),
    # Decided
    Case("नीलम राजेंद्र कुलकर्णी", "धायरी", "हवेली", A.SALARIED, P.EDUCATION,
         [("नीलम राजेंद्र कुलकर्णी", R.SELF, "शिक्षण सेविका", 192000, "वेतन")], 25,
         [start(24), forward(21, OK_CLERK), forward(18, OK_REVIEWER),
          approve(15, "सर्व कागदपत्रे व शेरे तपासले. अर्ज मंजूर.")]),
    Case("संतोष मारुती लोखंडे", "घोटावडे", "मुळशी", A.DAILY_WAGE, P.SCHOLARSHIP,
         [("संतोष मारुती लोखंडे", R.SELF, "शेतमजूर", 66000, "मजुरी"),
          ("उषा लोखंडे", R.SPOUSE, "शेतमजूर", 45000, "मजुरी")], 40,
         [start(39), send_back(37, "स्वयंघोषणापत्रावर स्वाक्षरी नाही. कृपया पूर्तता करावी."),
          resubmit(32, "स्वाक्षरी केलेले स्वयंघोषणापत्र प्राप्त झाले."),
          forward(30, OK_CLERK), forward(26, OK_REVIEWER),
          approve(22, "दुरुस्तीनंतर सर्व बाबी पूर्ण आहेत. अर्ज मंजूर.")]),
    Case("राहुल भीमराव वाघमारे", "मांजरी", "हवेली", A.SELF_EMPLOYED, P.OTHER,
         [("राहुल भीमराव वाघमारे", R.SELF, "व्यावसायिक", 310000, "व्यवसाय")], 30,
         [start(29), forward(26, OK_CLERK), forward(22, OK_REVIEWER),
          reject(19, "एकाच उत्पन्न वर्षासाठी यापूर्वीच अर्ज सादर केलेला आढळला. त्यामुळे अर्ज नामंजूर.")]),
    # Entered in English, one or more for each status
    Case("Rahul Sanjay Patil", "Malegaon", "Baramati", A.DAILY_WAGE, P.EDUCATION,
         [("Rahul Sanjay Patil", R.SELF, "Farm labourer", 52000, "Daily wages"),
          ("Sangeeta Patil", R.SPOUSE, "Farm labourer", 46000, "Daily wages"),
          ("Aarav Patil", R.SON, "Student", 0, None)], 1, english=True),
    Case("Priya Mahesh Sawant", "Nhavare", "Shirur", A.SELF_EMPLOYED, P.GOVERNMENT_SCHEME,
         [("Priya Mahesh Sawant", R.SELF, "Tailoring", 84000, "Business"),
          ("Mahesh Sawant", R.SPOUSE, "Auto-rickshaw driver", 98000, "Business")], 3,
         missing=(D.INCOME_PROOF,), english=True),
    Case("Suresh Ganpat Bhosale", "Supe", "Baramati", A.LANDOWNER, P.GOVERNMENT_SCHEME,
         # Declared income is lower than the family total.
         [("Suresh Ganpat Bhosale", R.SELF, "Farmer", 110000, "Farming"),
          ("Nikhil Bhosale", R.SON, "Private job", 138000, "Salary")], 4, [start(3)],
         declared_income=110000, english=True),
    Case("Neha Vinod Thakur", "Ranjangaon", "Shirur", A.SALARIED, P.SCHOLARSHIP,
         [("Neha Vinod Thakur", R.SELF, "Office assistant", 156000, "Salary"),
          ("Vinod Thakur", R.SPOUSE, "Security guard", 132000, "Salary")], 9,
         [start(8), forward(7, OK_CLERK_EN),
          send_back(5, "The self-declaration is not signed. Please submit a signed copy."),
          resubmit(2, "The applicant submitted a signed self-declaration.")], english=True),
    Case("Thomas Peter Fernandes", "Morgaon", "Baramati", A.PENSIONER, P.MEDICAL,
         [("Thomas Peter Fernandes", R.SELF, "Retired", 192000, "Pension"),
          ("Maria Fernandes", R.SPOUSE, "Homemaker", 0, None)], 7,
         [start(6), forward(4, "The medical certificate is not available. Other documents are checked.")],
         missing=(D.ADDITIONAL,), english=True),
    Case("Ayesha Imran Khan", "Shikrapur", "Shirur", A.DAILY_WAGE, P.EDUCATION,
         [("Ayesha Imran Khan", R.SELF, "Tailoring", 45000, "Business"),
          ("Imran Khan", R.SPOUSE, "Carpenter", 90000, "Daily wages")], 8,
         [start(7), forward(5, OK_CLERK_EN), forward(3, OK_REVIEWER_EN)], english=True),
    Case("Kiran Baban Shelar", "Pandare", "Baramati", A.SALARIED, P.SCHOLARSHIP,
         [("Kiran Baban Shelar", R.SELF, "Shop assistant", 174000, "Salary")], 6,
         [start(5), send_back(4, "Income proof is not attached. Please submit it.")],
         missing=(D.INCOME_PROOF,), english=True),
    Case("Pooja Anil Wagh", "Talegaon Dhamdhere", "Shirur", A.SALARIED, P.EDUCATION,
         [("Pooja Anil Wagh", R.SELF, "Nursery teacher", 186000, "Salary")], 22,
         [start(21), forward(19, OK_CLERK_EN), forward(16, OK_REVIEWER_EN),
          approve(13, "Checked all documents and remarks. The application is approved.")], english=True),
    Case("Amit Dilip Salunke", "Loni Bhapkar", "Baramati", A.SELF_EMPLOYED, P.OTHER,
         [("Amit Dilip Salunke", R.SELF, "Trader", 325000, "Business")], 27,
         [start(26), forward(23, OK_CLERK_EN), forward(20, OK_REVIEWER_EN),
          reject(17, "An application for the same income year already exists. The application is rejected.")],
         english=True),
]


def seed_demo_data(db: Session, uploads_dir: Path, now: datetime | None = None) -> None:
    """Add demo users and applications. The caller commits."""
    now = now or utc_now()
    officers = _add_users(db, now)
    settings = settings_service.load(db)
    written: list[Path] = []
    try:
        for number, case in enumerate(CASES, start=1):
            _CaseBuilder(db, case, number, officers, settings, uploads_dir, now, written).build()
        db.flush()
    except Exception:
        for path in written:
            path.unlink(missing_ok=True)
        raise


def _add_users(db: Session, now: datetime) -> dict[Role, User]:
    created = now - timedelta(days=90)
    officers = {
        role: User(
            name=name,
            name_mr=name_mr,
            email=email,
            role=role.value,
            password_hash=hash_password(DEMO_PASSWORD),
            created_at=created,
        )
        for role, email, name, name_mr in DEMO_USERS
    }
    for user in officers.values():  # one at a time, so ids follow the listed order
        db.add(user)
        db.flush()
    return officers


def _income_year(day: datetime) -> str:
    """The last completed April-to-March year."""
    local = day.astimezone(IST)
    end = local.year if local.month >= 4 else local.year - 1
    return f"{end - 1}-{end % 100:02d}"


class _CaseBuilder:
    def __init__(
        self,
        db: Session,
        case: Case,
        number: int,
        officers: dict[Role, User],
        settings: SystemSettings,
        uploads_dir: Path,
        now: datetime,
        written: list[Path],
    ):
        self.db = db
        self.case = case
        self.number = number
        self.officers = officers
        self.settings = settings
        self.uploads_dir = uploads_dir
        self.now = now
        self.written = written
        self.documents: list[Document] = []
        self.assignment: ApplicationAssignment | None = None
        self.correction: ApplicationCorrection | None = None

    def build(self) -> None:
        self._submit()
        for index, step in enumerate(self.case.steps, start=1):
            self._apply(step, self._at(step.days_ago, index))

    def _at(self, days_ago: int, index: int) -> datetime:
        # Later steps on the same day get later times, and nothing is in the future.
        return self.now - timedelta(days=days_ago, minutes=60 - index)

    def _submit(self) -> None:
        case, clerk = self.case, self.officers[Role.CLERK]
        at = self._at(case.submitted_days_ago, 0)
        total = sum(member[3] for member in case.family)
        address = (
            f"House No. {self.number}, At Post {case.village}, Tal. {case.taluka}, Dist. Pune"
            if case.english
            else f"घर क्र. {self.number}, मु. पो. {case.village}, ता. {case.taluka}, जि. पुणे"
        )
        self.app = Application(
            reference_number=f"DEMO-INC-{at.astimezone(IST).year}-{self.number:04d}",
            applicant_name=case.name,
            applicant_address=address,
            village=case.village,
            taluka=case.taluka,
            district="Pune" if case.english else "पुणे",
            income_year=_income_year(at),
            annual_family_income=total if case.declared_income is None else case.declared_income,
            family_size=len(case.family),
            purpose=case.purpose.value,
            applicant_category=case.category.value,
            applicant_is_minor=int(case.minor),
            payment_reference=f"DEMO-PAY-{self.number:04d}",
            status=Status.SUBMITTED.value,
            version=1,
            submitted_at=at,
            due_at=compute_due_at(at, self.settings),
            created_at=at,
            updated_at=at,
        )
        self.db.add(self.app)
        self.db.flush()
        for name, relation, occupation, income, source in case.family:
            self.db.add(
                FamilyMember(
                    application_id=self.app.id,
                    name=name,
                    relationship_=relation.value,
                    occupation=occupation,
                    annual_income=income,
                    income_source=source,
                )
            )
        required = required_categories(
            self.settings, purpose=case.purpose, applicant_is_minor=case.minor
        )
        for category in required:
            self._add_document(category.code, at)
        self.db.flush()
        self._assign(Role.CLERK, clerk, at)
        missing = [d.category for d in self.documents if d.stored_name is None]
        self._event(
            EventAction.SUBMIT, clerk, None, Status.SUBMITTED, at,
            details={"missing_categories": missing},
        )

    def _add_document(self, category: DocumentCategory, at: datetime) -> None:
        document = Document(application_id=self.app.id, category=category.value, created_at=at)
        if category not in self.case.missing:
            self._attach_file(document, at)
        self.db.add(document)
        self.documents.append(document)

    def _attach_file(self, document: Document, at: datetime) -> None:
        category = DocumentCategory(document.category)
        document_type = DEFAULT_DOCUMENT_TYPES[category]
        if category is D.INCOME_PROOF:
            document_type = INCOME_TYPES.get(self.case.category, document_type)
        content = one_page_pdf(
            [
                "SYNTHETIC DEMO DOCUMENT - NOT A REAL RECORD",
                f"Type: {document_type}",
                f"Application: {self.app.reference_number}",
            ]
        )
        stored_name = f"{uuid.uuid4().hex}.pdf"
        path = self.uploads_dir / stored_name
        self.written.append(path)
        path.write_bytes(content)
        document.document_type = document_type
        document.file_name = f"{document_type}.pdf"
        document.stored_name = stored_name
        document.mime_type = "application/pdf"
        document.size_bytes = len(content)
        document.uploaded_by = self.officers[Role.CLERK].id
        document.uploaded_at = at

    def _apply(self, step: Step, at: datetime) -> None:
        old = Status(self.app.status)
        actor = self.officers[
            {
                Status.REVIEWER_REVIEW: Role.REVIEWER,
                Status.FINAL_REVIEW: Role.OFFICER,
            }.get(old, Role.CLERK)
        ]
        match step.action:
            case EventAction.START_REVIEW:
                self._move(Status.CLERK_REVIEW, at)
                self._event(step.action, actor, old, Status.CLERK_REVIEW, at)
            case EventAction.FORWARD:
                details = None
                if old is Status.CLERK_REVIEW:
                    details = self._verify_documents(actor, at)
                    new, next_role = Status.REVIEWER_REVIEW, Role.REVIEWER
                else:
                    new, next_role = Status.FINAL_REVIEW, Role.OFFICER
                self._move(new, at)
                self._event(step.action, actor, old, new, at, step.remarks, details=details)
                self._assign(next_role, actor, at)
            case EventAction.RETURN:
                self.correction = ApplicationCorrection(
                    application_id=self.app.id,
                    requested_by=actor.id,
                    returned_from=old.value,
                    correction_reason=step.remarks,
                    created_at=at,
                )
                self.db.add(self.correction)
                self.db.flush()
                self._move(Status.RETURNED, at)
                self._event(step.action, actor, old, Status.RETURNED, at, step.remarks)
                self._assign(Role.CLERK, actor, at)
            case EventAction.RESUBMIT:
                self._resubmit(step, actor, at)
            case EventAction.APPROVE | EventAction.REJECT:
                new = Status.APPROVED if step.action is EventAction.APPROVE else Status.REJECTED
                self.app.decided_at = at
                self._move(new, at)
                self._event(step.action, actor, old, new, at, step.remarks)
                self._end_assignment(at)

    def _resubmit(self, step: Step, actor: User, at: datetime) -> None:
        assert self.correction is not None
        self.correction.resubmitted_at = at
        self.correction.resubmitted_by = actor.id
        self.correction.resubmission_remarks = step.remarks
        for document in self.documents:  # everything is verified afresh
            document.verification_status = VerificationStatus.PENDING.value
            document.verified_by = document.verified_at = document.remarks = None
        self._move(Status.CLERK_REVIEW, at)
        self._event(step.action, actor, Status.RETURNED, Status.RESUBMITTED, at, step.remarks)
        self._event(
            EventAction.ACCEPT_RESUBMISSION, actor, Status.RESUBMITTED, Status.CLERK_REVIEW, at
        )
        self.correction = None

    def _verify_documents(self, actor: User, at: datetime) -> dict | None:
        """Verify every uploaded document; report empty slots as acknowledged by the clerk."""
        for document in self.documents:
            if document.stored_name is None:
                continue
            document.verification_status = VerificationStatus.VERIFIED.value
            document.verified_by = actor.id
            document.verified_at = at
            self._event(
                EventAction.DOCUMENT_STATUS_CHANGED, actor,
                Status.CLERK_REVIEW, Status.CLERK_REVIEW, at,
                category=EventCategory.DOCUMENT,
                details={
                    "document_id": document.id,
                    "category": document.category,
                    "old": VerificationStatus.PENDING.value,
                    "new": VerificationStatus.VERIFIED.value,
                },
            )
        unresolved = [d.category for d in self.documents if d.stored_name is None]
        return {"acknowledged_unresolved": unresolved} if unresolved else None

    def _move(self, status: Status, at: datetime) -> None:
        self.app.status = status.value
        self.app.version += 1
        self.app.updated_at = at

    def _assign(self, role: Role, by: User, at: datetime) -> None:
        self._end_assignment(at)
        self.assignment = ApplicationAssignment(
            application_id=self.app.id,
            assigned_to=self.officers[role].id,
            assigned_by=by.id,
            assigned_at=at,
        )
        self.db.add(self.assignment)
        self.db.flush()

    def _end_assignment(self, at: datetime) -> None:
        if self.assignment is not None:
            self.assignment.is_active = 0
            self.assignment.ended_at = at
            self.assignment = None
            self.db.flush()  # before a new active row, which must be unique

    def _event(
        self,
        action: EventAction,
        actor: User,
        old: Status | None,
        new: Status,
        at: datetime,
        remarks: str | None = None,
        *,
        category: EventCategory = EventCategory.WORKFLOW,
        details: dict | None = None,
    ) -> None:
        self.db.add(
            WorkflowEvent(
                application_id=self.app.id,
                category=category.value,
                action=action.value,
                actor_id=actor.id,
                actor_name=actor.name,
                actor_role=actor.role,
                from_status=old.value if old else None,
                to_status=new.value,
                remarks=remarks,
                correction_id=self.correction.id if self.correction else None,
                details_json=json.dumps(details, ensure_ascii=False) if details else None,
                created_at=at,
            )
        )
        self.db.flush()  # keeps event ids in the order things happened
