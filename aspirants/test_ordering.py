from django.test import TestCase, Client
from django.urls import reverse
from core.models import Constituency, County
from aspirants.models import Aspirant


class AspirantOrderingTest(TestCase):
    def setUp(self):
        self.client = Client()
        # Create aspirants in non-priority order
        Aspirant.objects.create(name="MP Candidate", role="mp", is_active=True)
        Aspirant.objects.create(name="President Candidate", role="president", is_active=True)
        Aspirant.objects.create(name="Governor Candidate", role="governor", is_active=True)
        Aspirant.objects.create(name="MCA Candidate", role="mca", is_active=True)

    def test_aspirant_list_ordering(self):
        """Verify that role=all returns aspirants in priority order (President first)"""
        url = reverse('aspirants:aspirant_list') + '?role=all'
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

        aspirants = list(response.context['aspirants'])

        # Priority order: president (1), governor (2), mp (5), mca (6)
        self.assertEqual(aspirants[0].role, 'president', f"First should be president, got {aspirants[0].role}")
        self.assertEqual(aspirants[1].role, 'governor', f"Second should be governor, got {aspirants[1].role}")
        self.assertEqual(aspirants[2].role, 'mp', f"Third should be mp, got {aspirants[2].role}")
        self.assertEqual(aspirants[3].role, 'mca', f"Fourth should be mca, got {aspirants[3].role}")


class AspirantDirectoryFilterAndUITest(TestCase):
    def setUp(self):
        self.client = Client()
        self.nairobi = County.objects.create(name="Nairobi", slug="nairobi", code="047")
        self.mombasa = County.objects.create(name="Mombasa", slug="mombasa", code="001")
        self.westlands = Constituency.objects.create(
            name="Westlands", slug="westlands", county=self.nairobi
        )
        self.list_url = reverse('aspirants:aspirant_list')

    def test_empty_directory_all_roles_shows_recruitment_cta(self):
        response = self.client.get(f"{self.list_url}?role=all")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Meet Your Leaders")
        self.assertContains(response, "Candidate Directory Opening Soon")
        self.assertContains(response, reverse('aspirants:aspirant_registration'))
        self.assertEqual(response.context['role_counts']['all'], 0)

    def test_empty_specific_role_offers_all_positions_link(self):
        response = self.client.get(f"{self.list_url}?role=governor")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No Governor Aspirants Yet")
        self.assertContains(response, "Explore All Positions")

    def test_search_county_and_role_counts(self):
        Aspirant.objects.create(
            name="Amina Hassan",
            role="governor",
            county=self.mombasa,
            description="Focused on port jobs and coastal enterprise.",
            is_active=True,
        )
        Aspirant.objects.create(
            name="Brian Odhiambo",
            role="mp",
            constituency=self.westlands,
            is_active=True,
        )
        Aspirant.objects.create(
            name="Grace Wanjiku",
            role="mca",
            county=self.nairobi,
            ward="Kilimani",
            is_active=True,
        )
        Aspirant.objects.create(
            name="Hidden Inactive",
            role="senator",
            county=self.nairobi,
            is_active=False,
        )

        # Unfiltered counts exclude inactive aspirants
        resp_all = self.client.get(f"{self.list_url}?role=all")
        self.assertEqual(resp_all.context['role_counts']['all'], 3)
        self.assertEqual(resp_all.context['role_counts']['governor'], 1)
        self.assertEqual(resp_all.context['role_counts']['mp'], 1)
        self.assertEqual(resp_all.context['role_counts']['mca'], 1)
        self.assertEqual(resp_all.context['role_counts']['senator'], 0)
        self.assertContains(resp_all, "Kilimani Ward, Nairobi")
        self.assertContains(resp_all, "Westlands, Nairobi")

        # County filter finds both direct county and constituency->county aspirants
        resp_nairobi = self.client.get(f"{self.list_url}?role=all&county=nairobi")
        names = [a.name for a in resp_nairobi.context['aspirants']]
        self.assertEqual(names, ["Brian Odhiambo", "Grace Wanjiku"])

        # Search query filters by name or ward
        resp_search = self.client.get(f"{self.list_url}?role=all&q=Kilimani")
        self.assertEqual([a.name for a in resp_search.context['aspirants']], ["Grace Wanjiku"])

        # No matches with filter shows filter reset state
        resp_none = self.client.get(f"{self.list_url}?role=all&q=NonexistentCandidate")
        self.assertContains(resp_none, "No Matching Aspirants Found")
        self.assertContains(resp_none, "Reset Search")

