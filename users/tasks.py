import logging
import random
from core.services.documents import save_document_once
from core.utils.tasking import shared_task
from users.models import Member

logger = logging.getLogger(__name__)


def membership_card_filename(member):
    return f"ukweli_party_card_v2_{member.uuid}.pdf"


@shared_task(autoretry_for=(Exception,), retry_backoff=True, retry_kwargs={'max_retries': 3})
def seed_members_task(target_count=75000):
    """Background task to seed members up to target_count."""
    current_count = Member.objects.count()
    if current_count >= target_count:
        return f"Already at target: {current_count}"
    
    batch_limit = 1000
    first_names = ['John', 'Jane', 'James', 'Mary', 'Peter', 'Grace', 'David', 'Faith', 'Joseph', 'Esther', 'Samuel', 'Mercy', 'Daniel', 'Joyce', 'Francis', 'Alice', 'George', 'Ann', 'Michael', 'Rose', 'Wanjiku', 'Otieno', 'Nanjala', 'Kipchoge', 'Kamau', 'Muthoni', 'Ochieng', 'Achieng', 'Wanyama', 'Nafula', 'Kimani', 'Nyambura', 'Odhiambo', 'Anyango', 'Kipkorir', 'Chebet', 'Maina', 'Njeri', 'Omondi', 'Akoth', 'Mutua', 'Mwende', 'Rotich', 'Chepkemoi', 'Njoroge', 'Wairimu', 'Okoth', 'Atieno', 'Kibet', 'Jepkorir']
    last_names = ['Kamau', 'Omondi', 'Kiptoo', 'Wanjiku', 'Juma', 'Odhiambo', 'Mutua', 'Wafula', 'Maina', 'Otieno', 'Kariuki', 'Njeri', 'Mwangi', 'Anyango', 'Njoroge', 'Wairimu', 'Kipkorir', 'Achieng', 'Kimani', 'Nyambura', 'Kibet', 'Chebet', 'Rotich', 'Chepkemoi', 'Koech', 'Jepchirchir', 'Kosgei', 'Jepkemboi', 'Cheruiyot', 'Cherono', 'Rono', 'Jepleting', 'Tanui', 'Jepkosgei', 'Lelei', 'Chepkoech', 'Mutai', 'Chepngeno', 'Lagat', 'Chelagat', 'Choge', 'Jepchumba', 'Sang', 'Chepchirchir', 'Kiprotich', 'Chepkirui', 'Korir', 'Chebet', 'Kirui', 'Chepkorir']

    total_added = 0
    while current_count < target_count:
        members = []
        # Calculate distinct start id for this batch
        start_id = 70000000 + current_count + random.randint(1, 1000)
        
        for i in range(min(batch_limit, target_count - current_count)):
            first = random.choice(first_names)
            last = random.choice(last_names)
            full_name = f"{first} {last}"
            id_number = str(start_id + i)
            phone = f"07{random.randint(10000000, 99999999)}"
            
            members.append(Member(full_name=full_name, id_number=id_number, phone_number=phone))
            
        Member.objects.bulk_create(members, ignore_conflicts=True)
        current_count = Member.objects.count()
        total_added += len(members)
        
    return f"Seeding complete. Added approx {total_added} members. Total: {current_count}"

@shared_task(
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
    acks_late=True,
    reject_on_worker_lost=True,
)
def generate_member_card_task(member_uuid):
    """Background task to generate and save a member card."""
    try:
        member = Member.objects.filter(uuid=member_uuid).first()
        if member is None:
            return "Member unavailable"
        if member.membership_card:
            return f"Card already exists for {member.uuid}"
        from .services import build_member_card_pdf
        buffer = build_member_card_pdf(member)
        
        filename = membership_card_filename(member)
        if not save_document_once(member, "membership_card", filename, buffer):
            return "Card already exists or member unavailable"

        return f"Card generated and saved for {member.uuid}"
    except Exception as e:
        logger.exception("Error generating member card for %s", member_uuid)
        raise
