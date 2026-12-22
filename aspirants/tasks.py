import logging
from django.utils import timezone
from core.services.documents import save_document_once
from core.utils.tasking import shared_task
from .models import AspirantRegistration
from .services import build_aspirant_profile_pdf, build_aspirants_report_pdf

logger = logging.getLogger(__name__)

@shared_task(
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
    acks_late=True,
    reject_on_worker_lost=True,
)
def generate_aspirant_profile_pdf_task(aspirant_uuid):
    """Generate and save the profile PDF for a single aspirant."""
    try:
        aspirant = AspirantRegistration.objects.filter(uuid=aspirant_uuid).first()
        if aspirant is None:
            return "Application unavailable"
        if aspirant.profile_pdf:
            return f"Profile PDF already exists for {aspirant.uuid}"
        buffer = build_aspirant_profile_pdf(aspirant)
        
        filename = f"Profile_{aspirant.uuid}.pdf"
        if not save_document_once(aspirant, "profile_pdf", filename, buffer):
            return "Document already exists or record unavailable"

        return f"Profile PDF generated for {aspirant.uuid}"
    except Exception as e:
        logger.exception("Error generating aspirant profile PDF for %s", aspirant_uuid)
        raise

@shared_task(
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
    acks_late=True,
    reject_on_worker_lost=True,
)
def generate_aspirants_report_pdf_task(report_id):
    """
    Generate the full aspirants report and save to PartyReport.
    """
    try:
        from core.models import PartyReport
        report = PartyReport.objects.filter(pk=report_id).first()
        if report is None:
            return "Report unavailable"
        if report.pdf_file:
            return f"Aspirants report #{report_id} already exists."
        
        buffer = build_aspirants_report_pdf()
        
        filename = f"Ukweli_Aspirants_Report_{timezone.now().strftime('%Y%m%d')}.pdf"
        if not save_document_once(report, "pdf_file", filename, buffer):
            return "Document already exists or record unavailable"

        return f"Aspirants report #{report_id} generated successfully."
    except Exception as e:
        logger.exception("Error generating aspirants list PDF for report %s", report_id)
        raise
