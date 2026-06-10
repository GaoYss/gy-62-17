from django.db.models import Max, Count

from backend.appointments.models import Appointment
from backend.visits.models import VisitRecord

from .models import Resident


FIELDS = [
    "id",
    "name",
    "gender",
    "age",
    "room_number",
    "care_level",
    "emergency_contact",
    "emergency_phone",
    "medical_notes",
    "created_at",
    "updated_at",
]


def serialize_resident(resident, last_visit_time=None, pending_appointments_count=0):
    data = {
        "id": resident.id,
        "name": resident.name,
        "gender": resident.gender,
        "age": resident.age,
        "room_number": resident.room_number,
        "care_level": resident.care_level,
        "emergency_contact": resident.emergency_contact,
        "emergency_phone": resident.emergency_phone,
        "medical_notes": resident.medical_notes,
        "created_at": resident.created_at.isoformat(),
        "updated_at": resident.updated_at.isoformat(),
        "last_visit_time": last_visit_time.isoformat() if last_visit_time else None,
        "pending_appointments_count": pending_appointments_count,
    }
    return data


def list_residents():
    residents = list(Resident.objects.all())
    resident_ids = [r.id for r in residents]

    last_visits = dict(
        VisitRecord.objects.filter(appointment__resident_id__in=resident_ids)
        .values("appointment__resident_id")
        .annotate(last_time=Max("check_in_time"))
        .values_list("appointment__resident_id", "last_time")
    )

    pending_counts = dict(
        Appointment.objects.filter(resident_id__in=resident_ids, status__in=["pending", "approved"])
        .values("resident_id")
        .annotate(count=Count("id"))
        .values_list("resident_id", "count")
    )

    result = []
    for resident in residents:
        result.append(
            serialize_resident(
                resident,
                last_visit_time=last_visits.get(resident.id),
                pending_appointments_count=pending_counts.get(resident.id, 0),
            )
        )
    return result


def create_resident(payload):
    data = {field: payload.get(field) for field in FIELDS if field in payload}
    data.pop("id", None)
    data.pop("created_at", None)
    data.pop("updated_at", None)
    return Resident(**data)


def get_resident_detail(resident):
    last_visit = (
        VisitRecord.objects.filter(appointment__resident_id=resident.id)
        .order_by("-check_in_time")
        .first()
    )
    last_visit_time = last_visit.check_in_time if last_visit else None

    pending_count = Appointment.objects.filter(
        resident_id=resident.id, status__in=["pending", "approved"]
    ).count()

    return serialize_resident(
        resident,
        last_visit_time=last_visit_time,
        pending_appointments_count=pending_count,
    )


def update_resident(resident, payload):
    for field in FIELDS:
        if field not in {"id", "created_at", "updated_at"} and field in payload:
            setattr(resident, field, payload[field])
    resident.save()
    return resident
