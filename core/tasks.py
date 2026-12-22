import logging
from django.db.models import F
from core.services.documents import save_document_once
from core.utils.tasking import shared_task
from .models import Event, GatePass
from .services.pdf import build_gate_pass_pdf

logger = logging.getLogger(__name__)


def _count_pass(gate_pass):
    Event.objects.filter(pk=gate_pass.event_id).update(
        gate_pass_downloads=F("gate_pass_downloads") + 1
    )


@shared_task(
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
    acks_late=True,
    reject_on_worker_lost=True,
)
def generate_gate_pass_task(gate_pass_id):
    """Background task to generate and save a gate pass PDF for an existing GatePass."""
    try:
        gate_pass = GatePass.objects.filter(pk=gate_pass_id).first()
        if gate_pass is None:
            return "Gate pass unavailable"
        if gate_pass.pdf_file:
            return f"Gate pass {gate_pass.code} already exists"
        event = gate_pass.event
        code = gate_pass.code
        
        # Build the PDF buffer
        buffer = build_gate_pass_pdf(event, code)
        
        # Save PDF to existing gate_pass
        filename = f"gate_pass_{event.slug}_{code}.pdf"
        if not save_document_once(gate_pass, "pdf_file", filename, buffer, after_save=_count_pass):
            return "Gate pass already exists or record unavailable"

        return f"Gate pass {code} generated and saved for event {event.title}"
    except Exception as e:
        logger.exception("Error generating gate pass %s", gate_pass_id)
        raise
