"""Seed ten sourced, editable newsroom articles with original graphic covers."""

from io import BytesIO
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils.html import escape
from django.utils.text import slugify
from PIL import Image, ImageDraw, ImageFont

from core.models import BlogPost


PARTY = "https://ukweliparty.org/docs/2026_UP%20Constitution.pdf"
CAMPAIGN = "https://bonifacemwangi.com/"
ELECTION = "https://capitalfm.africa/boniface-mwangi-ukweli-party-leader-2027-election-kenya/"
CITIZEN = "https://citizen.digital/article/boniface-mwangi-reveals-kenyans-have-donated-ksh8m-to-his-presidential-campaign-n392004"

# Each entry is title, category, three original paragraphs, and a primary source.
ARTICLES = [
    (
        "Boniface Mwangi and the Case for Accountable Leadership", "news",
        [
            "Boniface Mwangi was elected Ukweli Party leader at the party’s National Delegates Conference in June 2026. The move gave the activist and presidential aspirant a formal political platform ahead of the 2027 election. Reporting at the time described a focus on membership, local structures and leaders who serve the public.",
            "His campaign presents integrity and stewardship of public money as central tests of leadership. These are commitments that voters can examine in concrete terms: who makes decisions, how campaign money is raised, how candidates are selected and how leaders report back after taking office.",
            "Ukweli Party’s constitution also identifies ethics, accountability and prudent management of public resources among its values. Whether those principles shape everyday party decisions will matter as much as speeches. A credible leadership culture has to be visible from the ward level to the national office.",
        ], ELECTION,
    ),
    (
        "What Zero Tolerance for Corruption Should Mean in Practice", "policy",
        [
            "Ukweli Party’s constitution lists zero tolerance for corruption and malfeasance as a core value. That principle becomes useful to citizens when it is translated into open budgets, traceable procurement, independent oversight and consequences for wrongdoing.",
            "A practical accountability agenda begins before a contract is signed. Public institutions can publish tender criteria, award decisions, contract values, delivery milestones and payment records in forms ordinary people can inspect. Leaders should also declare interests and explain decisions where a conflict may arise.",
            "No single slogan can repair broken institutions. Citizens need records they can check, officials willing to answer questions and watchdogs able to work without interference. This article is an explanation of the party’s stated value, rather than an announcement of a new government programme.",
        ], PARTY,
    ),
    (
        "The People's Agenda Must Begin with Listening", "opinion",
        [
            "Boniface Mwangi’s campaign says its manifesto is being shaped through conversations with Kenyans. Its website invites volunteers, local hosts and people from different counties to take part. Listening is meaningful only when the concerns raised influence priorities.",
            "A town hall can ask what a local clinic lacks, which road prevents trade or why young people cannot access work. The next step is to publish what was heard, state what can be addressed and explain the costs and trade-offs. Residents should be able to challenge the answer.",
            "A people-centred agenda is a continuing relationship, not a one-day event. This editorial view calls for local feedback to remain visible throughout a campaign and after an election, with regular reporting on promises made and progress achieved.",
        ], CAMPAIGN,
    ),
    (
        "Campaign Finance and the Public's Right to Know", "news",
        [
            "In an October 2026 interview reported by Citizen Digital, Boniface Mwangi said Kenyans had donated about KSh 8 million to his presidential campaign. He described a volunteer-driven approach and acknowledged the importance of reporting how campaign money is spent.",
            "The report also records his concern that donors may expect favours later. That risk makes clear expenditure records valuable to supporters and the wider public alike. A useful report would show the amounts received, broad spending categories and the checks used to prevent improper influence.",
            "The donation figure was Mwangi’s statement at the time of that interview, not a current audited total. Readers should consult the original report for the full context and seek updated disclosures as the campaign develops.",
        ], CITIZEN,
    ),
    (
        "Better Public Schools Start with Reliable Funding", "policy",
        [
            "Boniface Mwangi’s campaign platform calls for quality public education, more predictable funding per learner and better support for universities and technical training. It also proposes school meals linked to local farmers. These are campaign proposals, not measures already in force.",
            "For families, the first test is simple: do schools receive funds on time, and can they keep classrooms running without surprise charges? Predictable funding helps headteachers plan for books, meals, repairs and staff. Clear public reporting can show where money reaches learners and where delays occur.",
            "Education policy also needs to account for different local circumstances. Rural transport, disability access and the cost of practical training all affect whether a child or student can use the opportunity offered. The campaign’s published plan is a starting point for those questions.",
        ], CAMPAIGN,
    ),
    (
        "Health Care That Reaches the Dispensary", "policy",
        [
            "The campaign’s health platform calls for transparent financing, dependable medicine supplies and fair treatment of health workers. It argues that illness should not drive families into financial distress. These commitments require careful budgeting and public scrutiny before they can become policy.",
            "A village dispensary is where many people first judge whether health reform works. Stock records, timely payments and a clear route for patients to report missing medicines can reveal problems early. Health workers also need the equipment and predictable support to provide care safely.",
            "The promise of wider access should be measured through ordinary experience: waiting times, available medicine, maternal care and what patients actually pay. Publishing those measures would let communities see whether reforms make a difference.",
        ], CAMPAIGN,
    ),
    (
        "Jobs and Small Businesses Need Rules They Can Trust", "policy",
        [
            "Boniface Mwangi’s published campaign plan links employment to simpler licensing, prompt payment of legitimate public bills and support for local production. It presents these ideas as ways to let small firms and young suppliers grow without being trapped by costs or delayed invoices.",
            "A trader needs to know the price of a permit before opening a stall. A supplier needs to know when a completed order will be paid. Transparent fees and documented payment timelines can help both groups plan, hire and invest with more confidence.",
            "The test for any jobs pledge is whether people can see real opportunities in their county and whether public funds reach the work promised. The proposals still need debate about cost, implementation and how results would be tracked.",
        ], CAMPAIGN,
    ),
    (
        "Why Devolution Needs Open County Decisions", "opinion",
        [
            "Ukweli Party’s constitution speaks of equitable opportunities, prudent use of public resources and branches across Kenya. Those values are relevant to county government, where decisions about local services and spending directly affect daily life.",
            "Residents should be able to follow a project from the budget meeting to the completed work. A county can publish plain-language plans, contract details, progress photographs and explanations for changes. Community meetings should make room for questions and written responses.",
            "This is an editorial argument for stronger local accountability. It does not claim that every county has already adopted these practices. The goal is to make public decisions understandable enough for residents to participate and to hold representatives to their commitments.",
        ], PARTY,
    ),
    (
        "Environmental Stewardship Is a Leadership Issue", "opinion",
        [
            "The Ukweli Party constitution includes sustainable management of the environment among its values. That commitment connects with daily questions about clean water, waste, land use and how communities prepare for climate shocks.",
            "Public leaders can ask whether a proposed project protects water sources, who bears its environmental costs and whether affected residents were heard. The answers should be available before a decision is final. A useful policy also considers jobs and livelihoods alongside conservation.",
            "This article explores the meaning of the party’s stated value. Specific projects and funding choices would need their own evidence, consultation and public debate. Environmental responsibility should be visible in decisions rather than reserved for a campaign slogan.",
        ], PARTY,
    ),
    (
        "A Fairer Kenya Requires Leadership Across Communities", "opinion",
        [
            "Ukweli Party describes itself as a social democratic movement of diverse citizens. Its constitution names inclusion and non-discrimination across gender, ethnicity, religion, age and disability as party values.",
            "For a political organisation, inclusion has practical tests. Who gets to speak at local meetings? Are venues accessible? Do people outside established networks have a fair route into party roles and candidate selection? Publishing clear processes can make participation easier to assess.",
            "No movement can claim broad representation simply by saying it welcomes everyone. Trust grows when members can see how decisions are made and can raise concerns without being ignored. These questions apply to party organising as well as to the government it hopes to form.",
        ], PARTY,
    ),
]


def cover(title, index):
    """Draw an abstract editorial graphic without implying a documentary photo."""
    palette = [("#0b5c36", "#d8eee1"), ("#103e32", "#e1f0e7"), ("#174f3e", "#d9ebe4")]
    dark, pale = palette[index % len(palette)]
    canvas = Image.new("RGB", (1200, 675), pale)
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, 1200, 164), fill=dark)
    draw.polygon([(810, 164), (1200, 164), (1200, 675), (560, 675)], fill="#bad9c5")
    draw.ellipse((850, 220, 1290, 660), fill="#9ac7aa")
    draw.rectangle((0, 626, 1200, 675), fill="#c4081b")
    font_path = next(
        (path for path in (
            Path("C:/Windows/Fonts/arialbd.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ) if path.exists()),
        None,
    )
    heading_font = ImageFont.truetype(str(font_path), 51) if font_path else ImageFont.load_default()
    font = ImageFont.truetype(str(font_path), 61) if font_path else ImageFont.load_default()
    draw.text((72, 50), "UKWELI NEWSWIRE", fill="white", font=heading_font)
    words = title.split()
    lines, current = [], ""
    for word in words:
        candidate = (current + " " + word).strip()
        if draw.textbbox((0, 0), candidate, font=font)[2] > 850 and current:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    for row, line in enumerate(lines[:5]):
        draw.text((72, 215 + row * 78), line, fill="#102820", font=font)
    buffer = BytesIO()
    canvas.save(buffer, format="WEBP", quality=88)
    return ContentFile(buffer.getvalue())


class Command(BaseCommand):
    help = "Create ten sourced, editable newsroom articles with original graphic covers."

    def handle(self, *args, **options):
        made = 0
        for index, (title, category, paragraphs, source) in enumerate(ARTICLES, 1):
            slug = slugify(title)
            body = "\n".join(f"<p>{escape(paragraph)}</p>" for paragraph in paragraphs)
            body += f'\n<p><strong>Source</strong> <a href="{escape(source)}" rel="noopener noreferrer" target="_blank">{escape(source)}</a></p>'
            post, created = BlogPost.objects.get_or_create(
                slug=slug,
                defaults={
                    "title": title,
                    "category": category,
                    "excerpt": paragraphs[0][:297] + "...",
                    "content": body,
                    "author": "Ukweli Editorial Desk",
                    "is_published": True,
                    "is_featured": False,
                },
            )
            if created:
                post.image.save(f"ukweli-newswire-{index:02d}.webp", cover(title, index), save=True)
                made += 1
        self.stdout.write(self.style.SUCCESS(f"Created {made} articles, {len(ARTICLES) - made} already present."))
