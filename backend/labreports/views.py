from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from audit.log import Action, record
from myhospital.schema import FILE_RESPONSE, DetailResponse

from .access import can_delete, can_download, can_list, can_upload
from .models import LabReport
from .serializers import LabReportSerializer, UploadSerializer

# Everything except the file bytes, so lists stay light.
LIST_FIELDS = [f.name for f in LabReport._meta.concrete_fields if f.name != "data"]


class LabReportListView(APIView):
    """GET /api/lab-reports/?patient=<id>   (patients: their own, no parameter needed)
    POST multipart: patient, title, report_date, notes, appointment, file"""

    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(
        parameters=[
            OpenApiParameter("patient", OpenApiTypes.INT, description="Patient id (staff only; patients see their own)")
        ],
        responses=LabReportSerializer(many=True),
    )
    def get(self, request):
        user = request.user
        if user.role == User.Role.PATIENT:
            patient_id = user.pk
        else:
            try:
                patient_id = int(request.query_params.get("patient", ""))
            except ValueError:
                return Response({"patient": "Choose a patient."}, status=status.HTTP_400_BAD_REQUEST)
        if not can_list(user, patient_id):
            return Response(status=status.HTTP_403_FORBIDDEN)
        reports = (
            LabReport.objects.filter(patient_id=patient_id)
            .only(*LIST_FIELDS)
            .select_related("uploaded_by")
        )
        return Response(LabReportSerializer(reports, many=True, context={"request": request}).data)

    @extend_schema(
        request={"multipart/form-data": UploadSerializer},
        responses={201: LabReportSerializer, 403: DetailResponse},
    )
    def post(self, request):
        serializer = UploadSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        if not can_upload(request.user, serializer.validated_data["patient"].pk):
            return Response(
                {"detail": "You can add reports only for your own patients."},
                status=status.HTTP_403_FORBIDDEN,
            )
        report = serializer.save()
        record(
            request,
            Action.REPORT_UPLOADED,
            f"Uploaded \"{report.title}\" for {report.patient.full_name or report.patient.email}",
            target=report,
        )
        return Response(
            LabReportSerializer(report, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class LabReportDetailView(APIView):
    """DELETE /api/lab-reports/<id>/ — the uploader or an admin."""

    permission_classes = [IsAuthenticated]

    @extend_schema(responses={204: None, 403: DetailResponse})
    def delete(self, request, pk):
        report = get_object_or_404(LabReport.objects.only(*LIST_FIELDS), pk=pk)
        if not can_list(request.user, report.patient_id):
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not can_delete(request.user, report):
            return Response(
                {"detail": "Only the person who uploaded this report can remove it."},
                status=status.HTTP_403_FORBIDDEN,
            )
        label = f"Deleted lab report \"{report.title}\" (patient #{report.patient_id})"
        report.delete()
        record(request, Action.REPORT_DELETED, label)
        return Response(status=status.HTTP_204_NO_CONTENT)


class LabReportFileView(APIView):
    """GET /api/lab-reports/<id>/file/ — the file itself."""

    permission_classes = [IsAuthenticated]

    @extend_schema(responses={**FILE_RESPONSE, 403: DetailResponse})
    def get(self, request, pk):
        report = get_object_or_404(LabReport, pk=pk)
        if not can_list(request.user, report.patient_id):
            return Response(status=status.HTTP_404_NOT_FOUND)
        if not can_download(request.user, report):
            return Response(
                {"detail": "Reception can file reports but not open them."},
                status=status.HTTP_403_FORBIDDEN,
            )
        response = HttpResponse(bytes(report.data), content_type=report.content_type)
        safe_name = report.file_name.replace('"', "")
        response["Content-Disposition"] = f'inline; filename="{safe_name}"'
        response["X-Content-Type-Options"] = "nosniff"
        return response
