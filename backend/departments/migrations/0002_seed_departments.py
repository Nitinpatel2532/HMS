from django.db import migrations

DEPARTMENTS = [
    ("Cardiology", "Heart and blood vessel care."),
    ("Neurology", "Brain, spine and nerve disorders."),
    ("Orthopedics", "Bones, joints and fractures."),
    ("Pediatrics", "Care for infants, children and teenagers."),
    ("Gynecology", "Women's reproductive health."),
    ("Dermatology", "Skin, hair and nail conditions."),
    ("Urology", "Urinary tract and male reproductive health."),
    ("ENT", "Ear, nose and throat."),
    ("Radiology", "X-ray, ultrasound, CT and MRI."),
    ("Emergency Medicine", "24x7 emergency and trauma care."),
    ("General Surgery", "General and specialised surgical procedures."),
    ("Nephrology", "Kidney care and dialysis."),
    ("Gastroenterology", "Stomach, liver and digestive system."),
    ("Pulmonology", "Lungs and breathing."),
    ("Ophthalmology", "Eye care and vision."),
    ("Psychiatry", "Mental health."),
    ("Pathology", "Lab tests and diagnostics."),
    ("Dentistry", "Teeth and oral health."),
    ("Physiotherapy / Rehabilitation", "Recovery, mobility and pain management."),
    ("Obstetrics", "Pregnancy and childbirth."),
    ("Endocrinology", "Diabetes, thyroid and hormones."),
]


def seed(apps, schema_editor):
    Department = apps.get_model("departments", "Department")
    for name, description in DEPARTMENTS:
        Department.objects.get_or_create(name=name, defaults={"description": description})


class Migration(migrations.Migration):
    dependencies = [
        ("departments", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed, migrations.RunPython.noop),
    ]
