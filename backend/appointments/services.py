from django.db.models import Max, Count
from django.utils.dateparse import parse_datetime

from backend.residents.models import Resident
from backend.residents.services import serialize_resident
from backend.visits.models import VisitRecord

from .models import Appointment


WRITE_FIELDS = [
    "resident",
    "resident_id",
    "family_name",
    "family_phone",
    "relationship",
    "visit_time",
    "visitor_count",
    "status",
    "notes",
]


def serialize_appointment(appointment, resident_last_visit=None, resident_pending_count=0):
    return {
        "id": appointment.id,
        "resident": serialize_resident(
            appointment.resident,
            last_visit_time=resident_last_visit,
            pending_appointments_count=resident_pending_count,
        ),
        "resident_id": appointment.resident_id,
        "family_name": appointment.family_name,
        "family_phone": appointment.family_phone,
        "relationship": appointment.relationship,
        "visit_time": appointment.visit_time.isoformat(),
        "visitor_count": appointment.visitor_count,
        "status": appointment.status,
        "notes": appointment.notes,
        "created_at": appointment.created_at.isoformat(),
        "updated_at": appointment.updated_at.isoformat(),
    }


def normalize_payload(payload):
    data = {field: payload.get(field) for field in WRITE_FIELDS if field in payload}
    if "resident" in data:
        data["resident_id"] = data.pop("resident")
    if "visit_time" in data and isinstance(data["visit_time"], str):
        data["visit_time"] = parse_datetime(data["visit_time"])
    return data


def list_appointments(status=None):
    queryset = Appointment.objects.select_related("resident")
    if status:
        queryset = queryset.filter(status=status)
    appointments = list(queryset)
    resident_ids = [a.resident_id for a in appointments]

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
    for appointment in appointments:
        result.append(
            serialize_appointment(
                appointment,
                resident_last_visit=last_visits.get(appointment.resident_id),
                resident_pending_count=pending_counts.get(appointment.resident_id, 0),
            )
        )
    return result


def get_appointment_detail(appointment):
    last_visit = (
        VisitRecord.objects.filter(appointment__resident_id=appointment.resident_id)
        .order_by("-check_in_time")
        .first()
    )
    last_visit_time = last_visit.check_in_time if last_visit else None

    pending_count = Appointment.objects.filter(
        resident_id=appointment.resident_id, status__in=["pending", "approved"]
    ).count()

    return serialize_appointment(
        appointment,
        resident_last_visit=last_visit_time,
        resident_pending_count=pending_count,
    )


def create_appointment(payload):
    data = normalize_payload(payload)
    Resident.objects.get(pk=data["resident_id"])
    return Appointment(**data)


def update_appointment(appointment, payload):
    data = normalize_payload(payload)
    for field, value in data.items():
        setattr(appointment, field, value)
    appointment.save()
    return appointment
