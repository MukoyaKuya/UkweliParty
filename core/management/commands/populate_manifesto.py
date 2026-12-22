from django.core.management.base import BaseCommand
from core.models import ManifestoItem
from core.services.manifesto_briefs import update_briefs


class Command(BaseCommand):
    help = 'Populates the Ukweli Party Manifesto data with its social-democratic governance agenda.'

    def handle(self, *args, **kwargs):
        self.stdout.write("Populating Ukweli Party manifesto data...")

        data = [
            {
                'title': 'Dismantling Corruption & Impunity',
                'slug': 'anti-corruption',
                'icon': '⚖️',
                'summary': 'Break away from extractive politics through open procurement, asset recovery, and leadership as patriotic public service.',
                'description': 'The Ukweli Party stands firmly against systemic corruption, patronage, and elite capture. We will enforce transparent open contracting across national and county governments, strengthen independent anti-corruption institutions, mandate public wealth declarations for state officers, and recover stolen public assets so every shilling serves mwananchi.',
                'target_revenue': 'Zero Tolerance to Graft & Open Public Budgets',
                'local_impact': 'Public funds reach hospitals, schools, and local communities instead of corrupt cartels.',
                'order': 1,
                'evidence': [
                    {'country': 'Botswana', 'desc': 'Strong institutional oversight and transparent resource management have consistently made it a continental leader in anti-corruption.'},
                    {'country': 'Singapore', 'desc': 'Independent enforcement and strict accountability transformed public service integrity and economic growth.'},
                ]
            },
            {
                'title': 'Full Implementation of the 2010 Constitution',
                'slug': 'constitutionalism',
                'icon': '📜',
                'summary': 'Defend constitutionalism, the Bill of Rights, separation of powers, and meaningful devolution across all 47 counties.',
                'description': 'The 2010 Constitution of Kenya is our social contract. Ukweli Party commits to its full and faithful implementation—protecting civil liberties, guaranteeing judicial independence, ending police brutality and extrajudicial abuses, and ensuring county governments receive timely, equitable resources.',
                'target_revenue': '100% Constitutional Compliance & Rule of Law',
                'local_impact': 'Protected citizen rights, accountable county governments, and a justice system that works for all.',
                'order': 2,
                'evidence': [
                    {'country': 'Kenya (2010)', 'desc': 'Chapter Four (Bill of Rights) and Chapter Six (Leadership and Integrity) provide a world-class blueprint waiting for honest leadership.'},
                ]
            },
            {
                'title': 'Universal Public Healthcare',
                'slug': 'healthcare',
                'icon': '⚕️',
                'summary': 'Guarantee affordable, high-quality healthcare as a human right—not a privilege reserved for the wealthy.',
                'description': 'No Kenyan should go bankrupt or lose a loved one due to inability to pay hospital bills. We will adequately fund public hospitals, equip primary health centres in every ward, support fair pay and dignity for healthcare workers, and build a transparent, corruption-free universal healthcare system.',
                'target_revenue': 'Universal Primary & Emergency Care Coverage',
                'local_impact': 'Stocked clinics, motivated medical staff, and dignified healthcare in every constituency.',
                'order': 3,
                'evidence': [
                    {'country': 'Rwanda', 'desc': 'Community-based universal health coverage dramatically expanded access and reduced maternal and child mortality.'},
                ]
            },
            {
                'title': 'Quality Public Education for All',
                'slug': 'education',
                'icon': '📚',
                'summary': 'Invest in accessible, well-funded public schools, TVETs, universities, and fair teacher welfare.',
                'description': 'Education is the foundation of social mobility and an informed democracy. Ukweli Party will prioritize public school infrastructure, capitation funding delivered on time, school feeding programs, dignified pay for teachers, and expanded technical and vocational education (TVET) aligned with real economic needs.',
                'target_revenue': 'Free, Well-Funded Basic Education & TVET Access',
                'local_impact': 'Every Kenyan child gets an equal start regardless of family income or region.',
                'order': 4,
                'evidence': []
            },
            {
                'title': 'Economic Justice & Living Wages',
                'slug': 'economic-justice',
                'icon': '💼',
                'summary': 'Build an equitable, inclusive economy that guarantees the right to work, fair taxation, and a living wage.',
                'description': 'An economy that enriches a tiny elite while punishing workers and small businesses with punitive taxes is unjust. Ukweli Party champions progressive taxation, protection for SMEs and informal sector workers (mama mboga, boda boda, artisans), living wages, and local manufacturing that creates decent jobs.',
                'target_revenue': 'Fair Taxation, SME Relief & Decent Jobs',
                'local_impact': 'Lower cost of living, thriving local enterprises, and dignified incomes for Kenyan families.',
                'order': 5,
                'evidence': []
            },
            {
                'title': 'Clean Water, Housing & Electricity',
                'slug': 'essential-services',
                'icon': '🏠',
                'summary': 'Deliver reliable, affordable essential utilities—clean water, dignified housing, and accessible energy for every household.',
                'description': 'Article 43 of our Constitution guarantees every citizen the right to accessible and adequate housing, clean and safe water, and reasonable standards of sanitation. We will invest in community water projects, genuine social housing, and affordable clean energy that lowers household and business costs.',
                'target_revenue': 'Universal Access to Basic Utilities',
                'local_impact': 'Healthier neighborhoods, lower energy bills, and dignified urban and rural living standards.',
                'order': 6,
                'evidence': []
            },
            {
                'title': 'Food Sovereignty & Farmer Support',
                'slug': 'food-sovereignty',
                'icon': '🌾',
                'summary': 'Protect small-scale farmers, eliminate agricultural cartels, and ensure Kenya feeds itself sustainably.',
                'description': 'Kenya has the land and talent to feed itself without recurring hunger crises. We will support smallholder farmers with transparent input access, irrigation, fair farm-gate prices, cooperative value addition, and climate-resilient agriculture—eliminating middlemen cartels that exploit producers.',
                'target_revenue': 'Food Security & Fair Farmer Incomes',
                'local_impact': 'Affordable food for families and sustainable prosperity in rural counties.',
                'order': 7,
                'evidence': []
            },
            {
                'title': 'Active Citizenship & Grassroots Power',
                'slug': 'active-citizenship',
                'icon': '✊',
                'summary': 'Organize power from the ward up through civic education, public participation, and transparent local governance.',
                'description': 'Democracy does not end at the ballot box. Ukweli Party is building a people-powered civic movement rooted in wards and constituencies—equipping citizens with civic education, budget-tracking tools, and genuine public participation so communities decide their own priorities.',
                'target_revenue': 'Nguvu kwa Mwananchi in All 47 Counties',
                'local_impact': 'Empowered citizens who hold elected leaders accountable every single day.',
                'order': 8,
                'evidence': []
            },
        ]

        created_slugs = []
        for item_data in data:
            slug = item_data.pop('slug')
            item_data.pop('evidence')
            _, created = ManifestoItem.objects.get_or_create(slug=slug, defaults=item_data)
            if created:
                created_slugs.append(slug)
        update_briefs(created_slugs, replace=False)
        self.stdout.write(self.style.SUCCESS(f"Created {len(created_slugs)} Ukweli manifesto items."))
