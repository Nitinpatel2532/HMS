# The Phase 1 appointment had no doctor or time slot. It only held test data,
# so it is dropped and rebuilt with doctors and slots in 0003.
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("appointments", "0001_initial"),
    ]

    operations = [
        migrations.DeleteModel(name="Appointment"),
    ]
