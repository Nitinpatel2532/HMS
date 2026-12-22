"""The fixed demo accounts. Their emails use a reserved domain, so no email is ever
delivered to them, and they have no password: the only way in is the demo login."""

from accounts.models import User

DOMAIN = "demo.hopewell.example"

ROLE_ACCOUNTS = {
    "admin": {"email": f"admin@{DOMAIN}", "first_name": "Aditi", "last_name": "Rao", "role": User.Role.ADMIN},
    "reception": {
        "email": f"reception@{DOMAIN}",
        "first_name": "Riya",
        "last_name": "Kapoor",
        "role": User.Role.RECEPTIONIST,
    },
    # The doctor and patient are created with the demo data (see seed.py).
    "doctor": {"email": f"dr.mehra@{DOMAIN}"},
    "patient": {"email": f"asha.verma@{DOMAIN}"},
}

ROLE_LABELS = {
    "admin": "Admin",
    "doctor": "Doctor",
    "reception": "Reception",
    "patient": "Patient",
}
