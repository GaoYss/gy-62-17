from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.db import IntegrityError
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from backend.common.http import error, list_response, ok, parse_json

from .models import VisitRecord
from .services import create_visit, get_visit_detail, list_visits, update_visit


@csrf_exempt
@require_http_methods(["GET", "POST", "OPTIONS"])
def visits_collection(request):
    if request.method == "GET":
        return list_response(list_visits())

    try:
        record = create_visit(parse_json(request))
        record.full_clean()
        record.save()
        record.appointment.status = "completed"
        record.appointment.save(update_fields=["status", "updated_at"])
        record.refresh_from_db()
        return ok(get_visit_detail(record), status=201)
    except (ObjectDoesNotExist, ValidationError, IntegrityError, KeyError, TypeError, ValueError) as exc:
        return error(str(exc))


@csrf_exempt
@require_http_methods(["GET", "PUT", "DELETE", "OPTIONS"])
def visit_detail(request, pk):
    record = get_object_or_404(VisitRecord.objects.select_related("appointment", "appointment__resident"), pk=pk)

    if request.method == "GET":
        return ok(get_visit_detail(record))

    if request.method == "DELETE":
        record.delete()
        return ok({"deleted": True})

    try:
        record = update_visit(record, parse_json(request))
        record.full_clean()
        record.save()
        return ok(get_visit_detail(record))
    except (ObjectDoesNotExist, ValidationError, IntegrityError, TypeError, ValueError) as exc:
        return error(str(exc))
