"""Builds the live-demo data: demo staff, doctors and patients, about two months of
visits with notes and prescriptions, bills, lab reports and some activity.

Everything demo is tied to users with is_demo=True, so a rebuild can remove it all
without touching real accounts. The data is generated relative to today, so the demo
always has visits today, a past to look at and bookings ahead.
"""

import random
from datetime import datetime, time, timedelta
from decimal import Decimal
from io import BytesIO

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from accounts.models import User
from appointments.models import Appointment
from audit.models import AuditLog
from billing.models import Invoice, InvoiceItem
from consultations.models import Consultation, PrescriptionItem
from departments.models import Department
from doctors.models import Availability, DoctorProfile
from labreports.models import LabReport

from .accounts import DOMAIN, ROLE_ACCOUNTS
from .models import DemoState

S = Appointment.Status
PAST_DAYS = 60
FUTURE_DAYS = 14

# key, first name, last name, department, qualification, years, fee, slot minutes
DOCTORS = [
    ("mehra", "Rajiv", "Mehra", "Cardiology", "MBBS, MD, DM (Cardiology)", 15, 800, 15),
    ("iyer", "Kavya", "Iyer", "Neurology", "MBBS, MD, DM (Neurology)", 12, 900, 20),
    ("khan", "Sameer", "Khan", "Orthopedics", "MBBS, MS (Orthopaedics)", 18, 700, 15),
    ("nair", "Lakshmi", "Nair", "Pediatrics", "MBBS, MD (Pediatrics)", 10, 600, 15),
    ("bose", "Ananya", "Bose", "Dermatology", "MBBS, MD (Dermatology)", 8, 650, 15),
    ("reddy", "Arjun", "Reddy", "ENT", "MBBS, MS (ENT)", 11, 600, 15),
    ("kulkarni", "Meera", "Kulkarni", "Gynecology", "MBBS, MS (Obstetrics & Gynaecology)", 14, 750, 20),
    ("joshi", "Vivek", "Joshi", "Gastroenterology", "MBBS, MD, DM (Gastroenterology)", 16, 900, 20),
]

MORNING = (time(10), time(13))
EVENING = (time(17), time(19))

# Per department: reasons, (symptoms, diagnosis, medicines, advice), and tests that may be billed.
CLINICAL = {
    "Cardiology": {
        "reasons": ["Chest discomfort", "BP follow-up", "Palpitations", "Breathlessness on walking"],
        "cases": [
            ("Mild chest tightness on exertion, no pain at rest.", "Stable angina",
             [("Aspirin 75 mg", "0-1-0", "30 days", "After food"), ("Atorvastatin 20 mg", "0-0-1", "30 days", "At night")],
             "Walk 30 minutes daily. Avoid oily food. Return at once if pain lasts more than 10 minutes."),
            ("Headache in the mornings, BP 150/95 at home.", "Essential hypertension",
             [("Amlodipine 5 mg", "1-0-0", "30 days", "Same time daily")],
             "Reduce salt. Check BP twice a week and keep a record."),
            ("Fluttering in the chest for a few seconds, twice a week.", "Benign palpitations",
             [("Propranolol 10 mg", "1-0-1", "14 days", "")],
             "Cut down on tea and coffee. Sleep 7 hours."),
        ],
        "tests": [("ECG", 300), ("Lipid profile", 600), ("2D Echo", 1800)],
    },
    "Neurology": {
        "reasons": ["Recurring headache", "Dizziness", "Numbness in hands", "Sleep problems"],
        "cases": [
            ("Throbbing one-sided headache with light sensitivity, 3 times a month.", "Migraine without aura",
             [("Naproxen 500 mg", "SOS", "As needed", "After food"), ("Flunarizine 5 mg", "0-0-1", "30 days", "At night")],
             "Keep a headache diary. Regular sleep and meals."),
            ("Spinning feeling when turning in bed.", "Benign positional vertigo",
             [("Betahistine 16 mg", "1-0-1", "10 days", "After food")],
             "Do the head exercises shown. Get up slowly."),
            ("Tingling in fingers at night.", "Carpal tunnel syndrome",
             [("Methylcobalamin 1500 mcg", "1-0-0", "30 days", "")],
             "Wear the wrist splint at night."),
        ],
        "tests": [("Vitamin B12", 700), ("MRI brain", 4500)],
    },
    "Orthopedics": {
        "reasons": ["Knee pain", "Lower back pain", "Shoulder stiffness", "Ankle sprain"],
        "cases": [
            ("Knee pain while climbing stairs, stiffness in the morning.", "Early osteoarthritis of the knee",
             [("Aceclofenac 100 mg", "1-0-1", "7 days", "After food"), ("Calcium + Vitamin D3", "0-1-0", "60 days", "After lunch")],
             "Quadriceps exercises daily. Avoid squatting."),
            ("Low back pain after lifting, no leg pain.", "Lumbar muscle strain",
             [("Etoricoxib 60 mg", "0-0-1", "5 days", "After food"), ("Thiocolchicoside 4 mg", "1-0-1", "5 days", "")],
             "Hot fomentation. Bend the knees, not the back, to lift."),
            ("Swelling of the right ankle after a twist.", "Grade 1 ankle sprain",
             [("Paracetamol 650 mg", "1-1-1", "3 days", "After food")],
             "Rest, ice, compression and elevation for 3 days."),
        ],
        "tests": [("X-ray knee", 450), ("X-ray spine", 550)],
    },
    "Pediatrics": {
        "reasons": ["Fever and cold", "Vaccination", "Cough", "Stomach ache"],
        "cases": [
            ("Fever 101°F for 2 days, runny nose.", "Viral upper respiratory infection",
             [("Paracetamol syrup 250 mg/5 ml", "5 ml SOS", "3 days", "If fever above 100°F"), ("Saline nasal drops", "2 drops 1-1-1", "5 days", "")],
             "Plenty of fluids. Return if fever lasts beyond 3 days."),
            ("Dry cough at night for a week.", "Allergic cough",
             [("Levocetirizine syrup", "2.5 ml 0-0-1", "7 days", "At night")],
             "Avoid dust and cold drinks."),
            ("Loose stools 4 times since yesterday.", "Acute gastroenteritis",
             [("ORS", "After each loose stool", "3 days", ""), ("Zinc syrup 20 mg", "5 ml 1-0-0", "14 days", "")],
             "Continue feeding. Watch for signs of dehydration."),
        ],
        "tests": [("Complete blood count", 350)],
    },
    "Dermatology": {
        "reasons": ["Skin rash", "Acne", "Hair fall", "Itching"],
        "cases": [
            ("Pimples on the face for 3 months.", "Acne vulgaris (moderate)",
             [("Adapalene 0.1% gel", "At night", "8 weeks", "Pea-sized amount"), ("Clindamycin 1% gel", "1-0-0", "8 weeks", "")],
             "Wash face twice a day with a mild cleanser. Do not squeeze pimples."),
            ("Itchy red patches on the arms.", "Contact dermatitis",
             [("Mometasone cream", "1-0-1", "7 days", "Thin layer"), ("Cetirizine 10 mg", "0-0-1", "7 days", "")],
             "Avoid the new detergent. Use plain moisturiser."),
            ("Increased hair fall for 2 months.", "Telogen effluvium",
             [("Biotin 10 mg", "1-0-0", "60 days", "")],
             "Balanced diet with protein. Hair fall usually settles in 3 months."),
        ],
        "tests": [("Thyroid profile", 550), ("Vitamin D", 900)],
    },
    "ENT": {
        "reasons": ["Ear pain", "Sore throat", "Blocked nose", "Hearing check"],
        "cases": [
            ("Pain in the left ear and blocked feeling.", "Acute otitis media",
             [("Amoxicillin 500 mg", "1-1-1", "5 days", "After food"), ("Ibuprofen 400 mg", "SOS", "3 days", "After food")],
             "Keep water out of the ear."),
            ("Sore throat and pain on swallowing.", "Acute pharyngitis",
             [("Azithromycin 500 mg", "1-0-0", "3 days", ""), ("Warm saline gargles", "3 times a day", "5 days", "")],
             "Warm fluids. Rest your voice."),
            ("Blocked nose and sneezing every morning.", "Allergic rhinitis",
             [("Fluticasone nasal spray", "2 puffs 1-0-0", "30 days", ""), ("Montelukast 10 mg", "0-0-1", "15 days", "")],
             "Steam inhalation. Keep the bedroom free of dust."),
        ],
        "tests": [("Audiometry", 500)],
    },
    "Gynecology": {
        "reasons": ["Routine check-up", "Irregular periods", "Antenatal visit", "Pelvic pain"],
        "cases": [
            ("Cycles every 40-45 days for 6 months.", "Polycystic ovary syndrome",
             [("Metformin 500 mg", "0-1-0", "60 days", "After lunch")],
             "Regular exercise and weight control. Review with scan report."),
            ("12 weeks pregnant, mild nausea.", "Normal pregnancy, first trimester",
             [("Folic acid 5 mg", "1-0-0", "30 days", ""), ("Doxylamine + Pyridoxine", "0-0-1", "10 days", "At night")],
             "Small frequent meals. Next visit after the anomaly scan."),
            ("Heavy bleeding during periods, tiredness.", "Menorrhagia with mild anaemia",
             [("Tranexamic acid 500 mg", "1-1-1", "During periods", ""), ("Ferrous ascorbate", "0-1-0", "60 days", "After lunch")],
             "Iron-rich diet."),
        ],
        "tests": [("Ultrasound pelvis", 1200), ("Haemoglobin", 200)],
    },
    "Gastroenterology": {
        "reasons": ["Acidity", "Stomach pain", "Constipation", "Liver check-up"],
        "cases": [
            ("Burning in the upper stomach after meals.", "Gastro-oesophageal reflux disease",
             [("Pantoprazole 40 mg", "1-0-0", "30 days", "Before breakfast")],
             "Avoid late dinners, spicy food and lying down after meals."),
            ("Bloating and cramps, alternating loose stools.", "Irritable bowel syndrome",
             [("Mebeverine 135 mg", "1-0-1", "14 days", "Before food")],
             "Regular meals. Reduce tea, coffee and fried food."),
            ("Fatty liver on a routine scan, no symptoms.", "Non-alcoholic fatty liver disease",
             [("Vitamin E 400 IU", "1-0-0", "60 days", "")],
             "Lose 5-7% body weight. Avoid alcohol and sugary drinks."),
        ],
        "tests": [("Liver function test", 650), ("Ultrasound abdomen", 1100)],
    },
}

PATIENTS = [
    # first, last, gender, age
    ("Asha", "Verma", "F", 52),
    ("Rohan", "Mehta", "M", 34), ("Priya", "Sharma", "F", 28), ("Imran", "Qureshi", "M", 46),
    ("Sneha", "Patil", "F", 31), ("Vikram", "Chauhan", "M", 61), ("Fatima", "Sheikh", "F", 39),
    ("Arjun", "Malhotra", "M", 25), ("Kavita", "Desai", "F", 57), ("Harish", "Pillai", "M", 68),
    ("Neha", "Agarwal", "F", 33), ("Sanjay", "Yadav", "M", 49), ("Pooja", "Saxena", "F", 26),
    ("Rahul", "Banerjee", "M", 41), ("Divya", "Menon", "F", 36), ("Manoj", "Tiwari", "M", 55),
    ("Anjali", "Ghosh", "F", 44), ("Karan", "Bhatia", "M", 29), ("Sunita", "Rawat", "F", 63),
    ("Deepak", "Mishra", "M", 38), ("Ritu", "Kaur", "F", 30), ("Farhan", "Ali", "M", 52),
    ("Lata", "Joshi", "F", 71), ("Nikhil", "Sinha", "M", 22), ("Meena", "Das", "F", 47),
    ("Aarav", "Gupta", "M", 6), ("Ishita", "Rao", "F", 4), ("Kabir", "Shah", "M", 9),
    ("Myra", "Fernandes", "F", 11), ("Vihaan", "Singh", "M", 3), ("Anaya", "Chopra", "F", 7),
    ("Suresh", "Naidu", "M", 59), ("Geeta", "Bhatt", "F", 50), ("Tarun", "Kapoor", "M", 44),
    ("Shabnam", "Khan", "F", 35), ("Ajay", "Thakur", "M", 66),
]
BLOOD_GROUPS = ["A+", "B+", "O+", "AB+", "O+", "B+", "A-", "O-"]

# Asha Verma (the demo patient) gets a story: day offset, doctor key, status.
ASHA_VISITS = [(-52, "mehra", S.COMPLETED), (-38, "joshi", S.COMPLETED), (-24, "mehra", S.COMPLETED),
               (-9, "bose", S.COMPLETED), (-3, "mehra", S.COMPLETED), (3, "mehra", S.CONFIRMED)]

TEST_RESULTS = {
    # test: [(parameter, value, unit, normal range)]
    "Lipid profile": [("Total cholesterol", "212", "mg/dL", "< 200"), ("LDL", "138", "mg/dL", "< 100"),
                      ("HDL", "44", "mg/dL", "> 40"), ("Triglycerides", "160", "mg/dL", "< 150")],
    "ECG": [("Rhythm", "Sinus", "", ""), ("Heart rate", "78", "bpm", "60-100"), ("QTc", "410", "ms", "< 450")],
    "Complete blood count": [("Haemoglobin", "12.8", "g/dL", "12-16"), ("WBC", "9,800", "/µL", "4,000-11,000"),
                             ("Platelets", "2.6", "lakh/µL", "1.5-4.0")],
    "Liver function test": [("SGPT", "58", "U/L", "< 40"), ("SGOT", "46", "U/L", "< 40"), ("Bilirubin", "0.9", "mg/dL", "0.2-1.2")],
    "Thyroid profile": [("TSH", "3.1", "µIU/mL", "0.4-4.0"), ("T3", "1.2", "ng/mL", "0.8-2.0"), ("T4", "8.1", "µg/dL", "5-12")],
    "Vitamin D": [("25-OH Vitamin D", "18", "ng/mL", "30-100")],
    "Vitamin B12": [("Vitamin B12", "190", "pg/mL", "200-900")],
    "Haemoglobin": [("Haemoglobin", "10.4", "g/dL", "12-16")],
}


def _aware(day, at):
    return timezone.make_aware(datetime.combine(day, at))


def _slot_times(doctor, availability, day):
    times = []
    for start, end in availability.get(day.weekday(), []):
        current = datetime.combine(day, start)
        while (current + timedelta(minutes=doctor.slot_minutes)).time() <= end:
            times.append(current.time())
            current += timedelta(minutes=doctor.slot_minutes)
    return times


def _report_pdf(patient, title, day, rows):
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, height - 60, f"{settings.HOSPITAL_NAME} Diagnostics")
    pdf.setFont("Helvetica", 10)
    pdf.drawString(50, height - 76, "Sample report for the live demo. Not a real medical record.")
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(50, height - 110, title)
    pdf.setFont("Helvetica", 10)
    pdf.drawString(50, height - 128, f"Patient: {patient.full_name}    Date: {day:%d %b %Y}")
    y = height - 160
    pdf.setFont("Helvetica-Bold", 10)
    for x, label in ((50, "Test"), (250, "Result"), (340, "Unit"), (430, "Normal range")):
        pdf.drawString(x, y, label)
    pdf.setFont("Helvetica", 10)
    for name, value, unit, normal in rows:
        y -= 18
        for x, text in ((50, name), (250, value), (340, unit), (430, normal)):
            pdf.drawString(x, y, text)
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def _demo_user(email, **fields):
    user = User.objects.filter(email=email).first()
    if user is None:
        user = User.objects.create_user(email=email, password=None, **fields)
    else:
        for key, value in fields.items():
            setattr(user, key, value)
    user.is_demo = True
    user.is_active = True
    user.is_email_verified = True
    user.is_staff = False
    user.is_superuser = False
    user.set_unusable_password()
    user.save()
    return user


def clear_demo_data():
    """Remove everything that belongs to the demo, keeping the fixed demo accounts."""
    demo_visits = Appointment.objects.filter(Q(patient__is_demo=True) | Q(doctor__user__is_demo=True))
    Invoice.objects.filter(Q(patient__is_demo=True) | Q(appointment__in=demo_visits)).delete()
    LabReport.objects.filter(patient__is_demo=True).delete()
    demo_visits.delete()
    AuditLog.objects.filter(Q(actor__is_demo=True) | Q(actor_email__iendswith="@" + DOMAIN)).delete()


@transaction.atomic
def build_demo_data(seed=None):
    rng = random.Random(seed if seed is not None else timezone.localdate().toordinal())
    today = timezone.localdate()
    now = timezone.localtime()

    clear_demo_data()

    # Staff accounts.
    admin = _demo_user(**ROLE_ACCOUNTS["admin"])
    reception = _demo_user(**ROLE_ACCOUNTS["reception"])

    # Doctors with weekly hours. Dr. Mehra (the demo doctor) also sees patients on
    # Sunday mornings, so the doctor demo always has visits today.
    doctors = []
    availability = {}
    for index, (key, first, last, dept_name, qualification, years, fee, slot) in enumerate(DOCTORS):
        department, _ = Department.objects.get_or_create(name=dept_name)
        user = _demo_user(f"dr.{key}@{DOMAIN}", first_name=first, last_name=last, role=User.Role.DOCTOR,
                          phone=f"98100{index:05d}")
        profile, _ = DoctorProfile.objects.update_or_create(
            user=user,
            defaults={
                "department": department,
                "qualification": qualification,
                "experience_years": years,
                "consultation_fee": fee,
                "slot_minutes": slot,
                "is_active": True,
                "bio": f"Dr. {first} {last} has {years} years of experience in {dept_name.lower()}. (Demo doctor)",
            },
        )
        hours = {day: [MORNING] for day in range(6)}
        for day in (range(5) if index % 2 == 0 else (0, 2, 4)):
            hours[day] = [MORNING, EVENING]
        if key == "mehra":
            hours[6] = [MORNING]
        profile.availability.all().delete()
        Availability.objects.bulk_create(
            Availability(doctor=profile, weekday=day, start_time=start, end_time=end)
            for day, blocks in hours.items()
            for start, end in blocks
        )
        availability[profile.pk] = hours
        doctors.append((key, profile))
    doctor_by_key = dict(doctors)

    # Patients. Anyone extra a demo user added earlier is removed.
    fixed_emails = [a["email"] for a in ROLE_ACCOUNTS.values()] + [f"dr.{d[0]}@{DOMAIN}" for d in DOCTORS]
    patients = []
    for index, (first, last, gender, age) in enumerate(PATIENTS):
        email = f"{first}.{last}@{DOMAIN}".lower()
        fixed_emails.append(email)
        born = today - timedelta(days=age * 365 + age // 4 + rng.randint(10, 300))
        patient = _demo_user(
            email,
            first_name=first,
            last_name=last,
            role=User.Role.PATIENT,
            gender=gender,
            date_of_birth=born,
            phone=f"9{rng.randint(700000000, 999999999)}",
            blood_group=rng.choice(BLOOD_GROUPS),
            address=rng.choice(["Arera Colony", "MP Nagar", "Kolar Road", "Shahpura", "Bairagarh", "TT Nagar"])
            + ", Bhopal",
        )
        patients.append(patient)
    User.objects.filter(is_demo=True).exclude(email__in=fixed_emails).delete()
    asha = patients[0]
    joined = [today - timedelta(days=rng.randint(PAST_DAYS + 5, 200)) for _ in patients]
    for patient, day in zip(patients, joined):
        patient.date_joined = _aware(day, time(rng.randint(9, 18), rng.randint(0, 59)))
    User.objects.bulk_update(patients, ["date_joined"])

    children = [p for p in patients if p.age is not None and p.age < 14]
    women = [p for p in patients if p.gender == "F" and (p.age or 0) >= 18]
    adults = [p for p in patients[1:] if (p.age or 0) >= 18]

    def candidates(department_name):
        if department_name == "Pediatrics":
            return children
        if department_name == "Gynecology":
            return women[1:]
        return adults

    # Visits.
    busy = set()  # (patient id, day, time) and (doctor id, day, time)
    visits = []

    def add_visit(patient, doctor, day, at, status, reason):
        busy.add(("p", patient.pk, day, at))
        busy.add(("d", doctor.pk, day, at))
        visits.append(Appointment(patient=patient, doctor=doctor, department=doctor.department, date=day,
                                  start_time=at, end_time=(datetime.combine(day, at) + timedelta(minutes=doctor.slot_minutes)).time(),
                                  status=status, reason=reason))

    for offset, key, status in ASHA_VISITS:
        doctor = doctor_by_key[key]
        day = today + timedelta(days=offset)
        while not _slot_times(doctor, availability[doctor.pk], day):
            day += timedelta(days=1)
        at = rng.choice(_slot_times(doctor, availability[doctor.pk], day)[:8])
        add_visit(asha, doctor, day, at, status, rng.choice(CLINICAL[doctor.department.name]["reasons"]))

    for offset in range(-PAST_DAYS, FUTURE_DAYS + 1):
        day = today + timedelta(days=offset)
        for key, doctor in doctors:
            times = [t for t in _slot_times(doctor, availability[doctor.pk], day) if ("d", doctor.pk, day, t) not in busy]
            if not times:
                continue
            if offset < 0:
                count = rng.randint(2, 5)
            elif offset == 0:
                count = rng.randint(5, 7) if key == "mehra" else rng.randint(3, 5)
            elif offset <= 7:
                count = rng.randint(1, 4)
            else:
                count = rng.randint(0, 2)
            for at in sorted(rng.sample(times, min(count, len(times)))):
                pool = [p for p in candidates(doctor.department.name) if ("p", p.pk, day, at) not in busy]
                if not pool:
                    continue
                patient = rng.choice(pool)
                if offset < 0:
                    status = S.CANCELLED if rng.random() < 0.1 else S.COMPLETED
                elif offset == 0:
                    status = S.COMPLETED if at < now.time() and rng.random() < 0.85 else (
                        S.BOOKED if rng.random() < 0.3 else S.CONFIRMED)
                else:
                    status = S.BOOKED if rng.random() < 0.4 else S.CONFIRMED
                add_visit(patient, doctor, day, at, status, rng.choice(CLINICAL[doctor.department.name]["reasons"]))

    Appointment.objects.bulk_create(visits, batch_size=500)
    for visit in visits:
        booked = visit.date - timedelta(days=rng.randint(1, 10))
        visit.created_at = _aware(min(booked, today), time(rng.randint(9, 19), rng.randint(0, 59)))
        if visit.created_at > timezone.now():
            visit.created_at = timezone.now() - timedelta(minutes=rng.randint(5, 600))
    Appointment.objects.bulk_update(visits, ["created_at"], batch_size=500)

    # Notes, prescriptions and bills for completed visits.
    completed = [v for v in visits if v.status == S.COMPLETED]
    consultations, medicines_for = [], []
    invoices, items_for, tests_done = [], [], []
    for visit in completed:
        clinical = CLINICAL[visit.department.name]
        symptoms, diagnosis, medicines, advice = rng.choice(clinical["cases"])
        is_child = (visit.patient.age or 30) < 14
        consultations.append(Consultation(
            appointment=visit,
            blood_pressure="" if is_child else f"{rng.randint(110, 150)}/{rng.randint(70, 95)}",
            pulse=rng.randint(64, 100),
            temperature=Decimal(f"{rng.uniform(97.6, 100.8):.1f}"),
            weight=Decimal(f"{rng.uniform(12, 30):.1f}") if is_child else Decimal(f"{rng.uniform(48, 92):.1f}"),
            spo2=rng.randint(95, 99),
            symptoms=symptoms,
            diagnosis=diagnosis,
            advice=advice,
            follow_up_date=visit.date + timedelta(days=rng.choice([14, 30])) if rng.random() < 0.4 else None,
        ))
        medicines_for.append(medicines)

        test = rng.choice(clinical["tests"]) if rng.random() < 0.35 or visit.patient == asha else None
        if test:
            tests_done.append((visit, test[0]))
        if rng.random() < 0.07 and visit.patient != asha:
            continue  # a few visits were never billed
        recent = (today - visit.date).days <= 1
        paid = not (recent and rng.random() < 0.4) and rng.random() > 0.03
        lines = [(f"Consultation — Dr. {visit.doctor.user.full_name}", visit.doctor.consultation_fee)]
        if test:
            lines.append((test[0], Decimal(test[1])))
        subtotal = sum(Decimal(price) for _, price in lines)
        discount = (subtotal * Decimal("0.1")).quantize(Decimal("1")) if rng.random() < 0.15 else Decimal(0)
        visit_time = _aware(visit.date, visit.start_time)
        invoices.append(Invoice(
            patient=visit.patient,
            appointment=visit,
            status=Invoice.Status.PAID if paid else Invoice.Status.UNPAID,
            discount=discount,
            payment_method=rng.choices(["UPI", "CASH", "CARD"], weights=[50, 35, 15])[0] if paid else "",
            paid_at=visit_time + timedelta(minutes=rng.randint(20, 50)) if paid else None,
            created_by=reception,
        ))
        items_for.append(lines)

    Consultation.objects.bulk_create(consultations, batch_size=500)
    PrescriptionItem.objects.bulk_create(
        [
            PrescriptionItem(consultation=c, medicine=m, dosage=d, duration=dur, instructions=ins, position=i)
            for c, medicines in zip(consultations, medicines_for)
            for i, (m, d, dur, ins) in enumerate(medicines)
        ],
        batch_size=1000,
    )
    Invoice.objects.bulk_create(invoices, batch_size=500)
    InvoiceItem.objects.bulk_create(
        [
            InvoiceItem(invoice=inv, description=desc, quantity=1, unit_price=price, position=i)
            for inv, lines in zip(invoices, items_for)
            for i, (desc, price) in enumerate(lines)
        ],
        batch_size=1000,
    )
    for invoice in invoices:
        invoice.created_at = _aware(invoice.appointment.date, invoice.appointment.start_time) + timedelta(minutes=15)
    Invoice.objects.bulk_update(invoices, ["created_at"], batch_size=500)

    # Lab reports, as PDFs, for some of the tests (and always for Asha's).
    reports = []
    for visit, test in tests_done:
        rows = TEST_RESULTS.get(test)
        if not rows or (visit.patient != asha and rng.random() < 0.6):
            continue
        report_day = min(visit.date + timedelta(days=1), today)
        data = _report_pdf(visit.patient, test, report_day, rows)
        reports.append(LabReport(
            patient=visit.patient, appointment=visit, title=test, report_date=report_day,
            notes="Sample report", file_name=f"{test.lower().replace(' ', '-')}.pdf",
            content_type="application/pdf", size=len(data), data=data, uploaded_by=reception,
        ))
    LabReport.objects.bulk_create(reports, batch_size=100)

    # Recent activity, so the activity log has something to show.
    activity = []
    since = timezone.now() - timedelta(days=3)
    A = AuditLog.Action
    for invoice, lines in zip(invoices, items_for):
        if invoice.paid_at and since <= invoice.paid_at <= timezone.now():
            total = sum(Decimal(p) for _, p in lines) - invoice.discount
            activity.append((invoice.paid_at, reception, A.INVOICE_PAID, "invoice", invoice.pk,
                             f"Took payment for {invoice.number}: Rs. {total} by {invoice.get_payment_method_display()}"))
    for visit in completed:
        at = _aware(visit.date, visit.start_time) + timedelta(minutes=12)
        if since <= at <= timezone.now():
            activity.append((at, visit.doctor.user, A.CONSULTATION_SAVED, "appointment", visit.pk,
                             f"Completed visit #{visit.pk} for {visit.patient.full_name}"))
    for visit in visits:
        if visit.date >= today and since <= visit.created_at <= timezone.now() and visit.status != S.COMPLETED:
            activity.append((visit.created_at, reception, A.APPOINTMENT_BOOKED, "appointment", visit.pk,
                             f"Booked {visit.patient.full_name} with Dr. {visit.doctor.user.full_name} "
                             f"on {visit.date:%d %b %Y} {visit.start_time:%H:%M}"))
    for user in (admin, reception):
        at = timezone.now() - timedelta(hours=rng.randint(2, 30))
        activity.append((at, user, A.LOGIN, "", "", f"Signed in: {user.email}"))
    entries = AuditLog.objects.bulk_create(
        [
            AuditLog(actor=user, actor_email=user.email, actor_role=user.role, action=action,
                     target_type=target_type, target_id=str(target_id), summary=summary[:255])
            for _, user, action, target_type, target_id, summary in activity
        ]
    )
    for entry, (at, *_rest) in zip(entries, activity):
        entry.created_at = at
    AuditLog.objects.bulk_update(entries, ["created_at"], batch_size=500)

    return {
        "doctors": len(doctors),
        "patients": len(patients),
        "appointments": len(visits),
        "bills": len(invoices),
        "lab_reports": len(reports),
    }


def ensure_fresh():
    """Rebuild the demo data once a day (on the first demo sign-in after midnight),
    or if any demo account is missing. Returns True if it was rebuilt."""
    role_emails = [a["email"] for a in ROLE_ACCOUNTS.values()]
    with transaction.atomic():
        state, _ = DemoState.objects.select_for_update().get_or_create(pk=1)
        built_today = state.seeded_at and timezone.localtime(state.seeded_at).date() == timezone.localdate()
        accounts_ok = User.objects.filter(email__in=role_emails, is_demo=True, is_active=True).count() == len(role_emails)
        if built_today and accounts_ok:
            return False
        build_demo_data()
        state.seeded_at = timezone.now()
        state.save(update_fields=["seeded_at"])
        return True
