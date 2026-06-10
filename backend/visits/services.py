from django.db.models import Max, Count
from django.utils.dateparse import parse_datetime

from backend.appointments.models import Appointment
from backend.appointments.services import serialize_appointment

from .models import VisitRecord


WRITE_FIELDS = [
    "appointment",
    "appointment_id",
    "check_in_time",
    "check_out_time",
    "visitor_temperature",
    "staff_name",
    "summary",
]


def serialize_visit(record, resident_last_visit=None, resident_pending_count=0):
    return {
        "id": record.id,
        "appointment": serialize_appointment(
            record.appointment,
            resident_last_visit=resident_last_visit,
            resident_pending_count=resident_pending_count,
        ),
        "appointment_id": record.appointment_id,
        "check_in_time": record.check_in_time.isoformat(),
        "check_out_time": record.check_out_time.isoformat() if record.check_out_time else None,
        "visitor_temperature": str(record.visitor_temperature) if record.visitor_temperature is not None else "",
        "staff_name": record.staff_name,
        "summary": record.summary,
        "created_at": record.created_at.isoformat(),
        "updated_at": record.updated_at.isoformat(),
    }


def normalize_payload(payload):
    data = {field: payload.get(field) for field in WRITE_FIELDS if field in payload}
    if "appointment" in data:
        data["appointment_id"] = data.pop("appointment")
    for key in ["check_in_time", "check_out_time"]:
        if key in data and isinstance(data[key], str) and data[key]:
            data[key] = parse_datetime(data[key])
    if data.get("check_out_time") == "":
        data["check_out_time"] = None
    return data


def list_visits():
    queryset = VisitRecord.objects.select_related("appointment", "appointment__resident")
    visits = list(queryset)
    resident_ids = [v.appointment.resident_id for v in visits]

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
    for visit in visits:
        result.append(
            serialize_visit(
                visit,
                resident_last_visit=last_visits.get(visit.appointment.resident_id),
                resident_pending_count=pending_counts.get(visit.appointment.resident_id, 0),
            )
        )
    return result


def get_visit_detail(record):
    last_visit = (
        VisitRecord.objects.filter(appointment__resident_id=record.appointment.resident_id)
        .order_by("-check_in_time")
        .first()
    )
    last_visit_time = last_visit.check_in_time if last_visit else None

    pending_count = Appointment.objects.filter(
        resident_id=record.appointment.resident_id, status__in=["pending", "approved"]
    ).count()

    return serialize_visit(
        record,
        resident_last_visit=last_visit_time,
        resident_pending_count=pending_count,
    )


def create_visit(payload):
    data = normalize_payload(payload)
    Appointment.objects.get(pk=data["appointment_id"])
    return VisitRecord(**data)


def update_visit(record, payload):
    data = normalize_payload(payload)
    for field, value in data.items():
        setattr(record, field, value)
    record.save()
    return record
