from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.views.decorators.http import require_GET


@require_GET
def health_check(_request):
    try:
        check_database()
    except DatabaseError:
        return JsonResponse(
            {"status": "degraded", "database": "unavailable"}, status=503
        )

    return JsonResponse({"status": "ok", "database": "ok"})


def check_database():
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        cursor.fetchone()
