"""Research notes and policy proposals for the eight Ukweli manifesto briefs."""

CONSTITUTION = ("Constitution of Kenya", "https://kenyalaw.org/akn/ke/act/2010/constitution/eng")

BRIEFS = {
    "anti-corruption": {
        "intro": "Corruption diverts money from essential services and weakens confidence in government. Article 227 sets a standard of fair, transparent and cost-effective procurement. The priority is to make each stage of spending traceable and to follow up when auditors, suppliers or residents identify a problem.",
        "sections": [
            ("Open public contracts", "Publish procurement plans, tender notices, awards, contract values, amendments and delivery milestones in a searchable register. Link payments to accepted work and make it possible to compare unit prices for common purchases. Publish lawful reasons for redactions and emergency awards. Verify ownership and conflicts of interest using authorized records before making awards."),
            ("Follow through on audits and complaints", "Require public bodies to assign an officer and deadline to each audit recommendation. Give suppliers, staff and residents confidential channels for reporting. Refer suspected offences to the appropriate investigative and prosecutorial agencies and support lawful asset recovery. Keep administrative review, prosecution and court decisions institutionally separate."),
            ("How progress should be tracked", "Publish rates of competitive awards, contracts with complete records, unexplained cost increases, closure of audit recommendations and amounts actually recovered. Report results by agency and county. Separate assets frozen from assets returned to the public."),
        ],
        "sources": [CONSTITUTION, ("Public Procurement and Asset Disposal Act", "https://kenyalaw.org/akn/ke/act/2015/33/eng@2022-12-31"), ("Botswana Directorate on Corruption and Economic Crime", "https://gov.bw/ministries/directorate-corruption-and-economic-crime"), ("Singapore Prevention of Corruption Act overview", "https://www.cpib.gov.sg/about-corruption/legislation-and-enforcement/prevention-of-corruption-act/")],
        "evidence": [
            ("Botswana", "bw", "Botswana’s anti-corruption directorate investigates complaints and reviews public-sector procedures. Kenya can use prevention reviews to find problems before they become criminal cases."),
            ("Singapore", "sg", "Singapore’s anti-corruption law covers bribery in both the public and private sectors. Kenya’s lesson is to investigate the officials and businesses involved while preserving independent oversight and due process."),
        ],
    },
    "constitutionalism": {
        "intro": "The 2010 Constitution distributes power, protects rights and gives counties a role in delivering services. Implementation requires predictable funding, oversight and accessible remedies when public bodies fall short.",
        "sections": [
            ("Make devolution work", "Publish a joint national and county record of who delivers each shared service and who pays for it. Publish a calendar for county transfers and follow up on delays. Where responsibilities move between governments, document the staff, assets, records and funding needed to keep services working."),
            ("Protect rights and independent oversight", "Maintain a public register of institutional responses to court orders and audit findings, subject to privacy and legal limits. Support access to legal aid and accessible complaint channels. Provide transparent appointments and funding processes for oversight institutions while leaving decisions to those institutions."),
            ("How progress should be tracked", "Monitor the timeliness of county transfers, the time taken to resolve service jurisdiction disputes, and whether public bodies act on court orders and audit recommendations. Publish corrective actions with owners and deadlines."),
        ],
        "sources": [CONSTITUTION, ("Controller of Budget mandate", "https://cob.go.ke/about-us/our-mandate/"), ("World Bank review of devolution and service delivery in Kenya", "https://documents1.worldbank.org/curated/en/520481645582955062/pdf/Making-Devolution-Work-for-Service-Delivery-in-Kenya.pdf")],
        "evidence": [("Kenya (2010)", "ke", "The Constitution establishes national and county governments and provides independent budget oversight. Kenya’s own experience shows that assigning functions needs to be matched by funding, clear accountability and coordination.")],
    },
    "healthcare": {
        "intro": "Universal healthcare means getting appropriate treatment without financial hardship. A household’s enrolment status alone does not show whether its clinic has essential medicines, whether a referral is completed or what the household still has to pay.",
        "sections": [
            ("Start with primary care", "Work with counties to map shortages in clinics, health workers, medicines and transport. Prioritize reliable supplies, maternal and child care, immunization, chronic disease screening, mental health support and follow-up through community health teams. Agree on referral routes so patients know where to go when a local facility cannot provide care."),
            ("Pay providers predictably and protect patients", "Publish the basic package, eligibility rules and any approved charges in plain language. Budget explicitly for people unable to contribute and give patients an offline way to resolve coverage or billing problems. Track claim payments and prevent duplicate billing without disclosing patient records."),
            ("How progress should be tracked", "Report essential medicine stock-outs, staffing gaps, completed referrals, claims payment times and household out-of-pocket spending. Check whether rural, informal settlement and low-income households see comparable improvements."),
        ],
        "sources": [CONSTITUTION, ("WHO Africa: Rwanda’s community-based health insurance", "https://ahop.afro.who.int/2025/10/24/new-policy-brief-on-community-based-health-insurance-for-achieving-universal-health-coverage-in-rwanda/")],
        "evidence": [("Rwanda", "rw", "Rwanda uses community-based insurance as part of its coverage system. The relevant lesson is to pool health costs and support households that cannot afford contributions, while monitoring remaining out-of-pocket costs and access to care.")],
    },
    "education": {
        "intro": "Free basic education is a constitutional right for children. It requires more than a place on a school register. Learners need teachers, materials, safe classrooms and support to remain in school when poverty, disability or distance makes attendance harder.",
        "sections": [
            ("Fund schools on time and fairly", "Publish school funding allocations and release dates. Use transparent allocations that recognize disability, remoteness, enrolment and poverty. Give school boards and parents simple records of receipts and spending. Target additional classrooms, sanitation and teacher deployment where shortages are greatest."),
            ("Support learning and practical skills", "Expand school meals first in areas with high food insecurity and use nutrition standards for procurement. Support early reading and mathematics, accessible materials, and routes back to school after interruption. Link vocational training to supervised placements, apprenticeships and graduate follow-up."),
            ("How progress should be tracked", "Measure when schools receive funding, attendance and completion, foundational learning, teacher vacancies, access for disabled learners, and employment or further training after TVET. Publish gaps by county while protecting pupils’ identities."),
        ],
        "sources": [CONSTITUTION, ("UNICEF Kenya education programme", "https://www.unicef.org/kenya/education"), ("Finnish National Agency for Education: school meals", "https://www.oph.fi/en/education-and-qualifications/school-meals-finland")],
        "evidence": [("Finland", "fi", "Finland treats school meals as part of the education day and sets nutrition and service standards. Kenya can apply those design principles to school feeding, using phased expansion and local evidence on attendance and delivery costs.")],
    },
    "economic-justice": {
        "intro": "Decent work needs reliable earnings, fair working conditions and businesses able to grow. A statutory wage floor requires enforcement, and a living wage goal should be assessed alongside living costs, productivity, employment and the realities of informal work.",
        "sections": [
            ("Set wage policy through social dialogue", "Review wages regularly with employers, unions and worker representatives, including informal and domestic workers. Publish the assumptions and evidence behind each recommendation. Make it easier to report wage theft, recover arrears and organize collectively. Pair new requirements with clear guidance for small employers."),
            ("Help small enterprises grow", "Simplify overlapping licenses and routine tax filing, and assess the distributional effects of proposed tax changes. Improve prompt payment for public suppliers and expand access to shared production facilities and verified apprenticeships. Assess industrial support against actual employment, productivity and value added."),
            ("How progress should be tracked", "Report earnings adjusted for inflation, wage complaints resolved, payment delays to suppliers, labour participation and job quality. Track effects on small firms and workers by sector and region before expanding interventions."),
        ],
        "sources": [CONSTITUTION, ("ILO minimum wage design and social dialogue", "https://www.ilo.org/topics/wages/minimum-wages/how-define-minimum-wage"), ("South African government notice on the national minimum wage", "https://www.gov.za/news/media-statements/minister-nomakhosazana-meth-increases-statutory-national-minimum-wage-r3023")],
        "evidence": [("South Africa", "za", "South Africa publishes national wage-floor adjustments and specifies coverage and exceptions. The useful lesson is a transparent review and enforcement process, with attention to vulnerable workers and local employment conditions.")],
    },
    "essential-services": {
        "intro": "A water connection that runs dry, a power connection a household cannot afford to use, and housing far from work all leave basic needs unmet. Kenya’s Constitution recognizes rights to clean and safe water, adequate housing and reasonable sanitation standards. Electricity access is a complementary service goal.",
        "sections": [
            ("Make water and sanitation reliable", "Identify areas with unsafe water, intermittent supply and poor sanitation. Repair leaks and broken pumps, protect catchments and publish water quality results. Where sewer networks cannot reach soon, fund safe collection and treatment of waste. Assign maintenance responsibilities and recurrent budgets before commissioning projects."),
            ("Upgrade settlements without uprooting livelihoods", "Work with residents to choose infrastructure and tenure improvements, including drainage, paths, lighting and sanitation. Add affordable rental and social housing near transport and jobs where land and budgets allow. Publish allocation rules, expected housing costs and safeguards for households affected by relocation."),
            ("Connect households and keep power affordable", "Compare grid extensions, mini-grids and standalone systems based on local demand and life-cycle cost. Target connection support to households otherwise unable to connect. Publish reliability and affordability measures alongside construction totals."),
            ("How progress should be tracked", "Measure supply hours, water quality, household sanitation access, housing costs, secure tenure and electricity outages. Report separately on low-income areas and remote communities so better average coverage does not mask persistent gaps."),
        ],
        "sources": [CONSTITUTION, ("World Bank evaluation of Kenya’s informal settlements project", "https://documents1.worldbank.org/curated/en/099205010262216711/pdf/BOSIB00be0e8020800a68b02235d729b923.pdf"), ("World Bank evaluation of household electrification", "https://ieg.worldbankgroup.org/evaluations/evaluation-world-bank-groups-support-electricity-access-sub-saharan-africa-fiscal-years-2015-25/chapter-3-effectiveness"), ("Brazil Ministry of Mines and Energy: Light for All", "https://www.gov.br/mme/pt-br/acesso-a-informacao/perguntas-frequentes/programa-luz-para-todos")],
        "evidence": [
            ("Kenya", "ke", "Kenya’s informal settlement upgrading and electricity connection programmes offer local examples of neighbourhood infrastructure and targeted connection support. Evaluate service quality and household costs after connection."),
            ("Brazil", "br", "Brazil’s Light for All programme targets households that have difficulty obtaining electricity service. Kenya can compare targeted connection support with mini-grid and off-grid options where settlement patterns differ."),
        ],
    },
    "food-sovereignty": {
        "intro": "Food security requires reliable access to nutritious food and viable livelihoods for producers. Policy must address drought, losses after harvest, unequal bargaining power and sudden supply shortfalls together.",
        "sections": [
            ("Invest in resilience before drought", "Support county extension and producer organizations with locally appropriate crops, pasture restoration and efficient irrigation. Protect water for other users, require maintenance plans and use seasonal forecasts and early warning to prepare drought responses. Make input support transparent and check that it reaches the intended farmers."),
            ("Make markets work for producers and consumers", "Strengthen licensed storage, grading and warehouse receipts, and publish market prices and fees so farmers can compare offers. Support aggregation and cold storage where there is enough demand to cover operating costs. Use transparent rules for reserves and temporary imports to limit consumer price spikes without undermining local harvests."),
            ("How progress should be tracked", "Monitor farm-gate prices, retail food prices, crop losses in storage and household food insecurity. Report access to extension, irrigation reliability and warehouse participation by region and farm size. Check for unintended effects on pastoralists and water users."),
        ],
        "sources": [("Kenya Warehouse Receipt System Act", "https://wrsc.go.ke/wp-content/uploads/2025/05/TheWarehouseReceiptSystemAct_No._8of2019-1.pdf"), ("India’s National Agriculture Market: market information", "https://www.enam.gov.in/web/pop-dashboard/market-info")],
        "evidence": [
            ("India", "in", "India’s National Agriculture Market publishes information on participating markets. For Kenya, digital price and trading tools should be paired with grading, payment safeguards and practical access for farmers who trade offline."),
            ("Kenya", "ke", "Kenya already has a legal framework for licensed warehouse receipts. Implementation priorities include accessible storage, transparent charges, credible grading and clear procedures when stored goods are lost."),
        ],
    },
    "active-citizenship": {
        "intro": "Public participation matters when residents have information before a decision and can see how their input changes the result. Ward-level access should work for people who cannot attend a meeting in person or use an online portal.",
        "sections": [
            ("Start participation before decisions are made", "Publish plain-language draft budgets and project choices ahead of meetings. Offer ward forums, SMS or written submissions and accessible formats. Invite groups that are often missing from consultations, and publish the time, place, budget limits and decision rules in advance."),
            ("Close the loop", "Publish a response showing which proposals were adopted, which were rejected and why. Link agreed projects to budget allocations, procurement records and delivery updates. Give communities routes to raise problems and record how those complaints were resolved. Keep citizens’ contact details out of public dashboards."),
            ("How progress should be tracked", "Report the share of decisions that include timely public notice, the range of communities represented, the share of selected projects funded and completed, and the time taken to answer complaints. Use independent citizen feedback to check whether formal meetings are delivering meaningful influence."),
        ],
        "sources": [CONSTITUTION, ("World Bank study of participatory budgeting in Makueni and West Pokot", "https://documents1.worldbank.org/curated/en/231501494574792952/pdf/Inclusive-and-effective-citizen-engagement-participatory-budgeting-Makueni-and-West-Pokot-counties.pdf")],
        "evidence": [("Kenya", "ke", "Makueni and West Pokot provide examples of participatory budgeting within Kenya’s devolved system. The practical lesson is to connect ward proposals to real budget choices and report back on implementation.")],
    },
}
