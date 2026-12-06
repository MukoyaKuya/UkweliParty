from django.core.management.base import BaseCommand
from django.db import transaction

from core.models import ManifestoEvidence, ManifestoItem


BRIEFS = {
    "niche-markets": {
        "summary": (
            "Break Kenya out of raw commodity dependence by building regulated, high-margin "
            "biopharma, medical venom, specialty livestock, and botanical extract export industries."
        ),
        "target_revenue": "KES 45B+ / Year",
        "description": (
            "Kenya has relied for decades on unprocessed agricultural exports whose global prices "
            "fluctuate outside our control. While our farmers work harder every season, the highest "
            "profits are captured abroad by foreign processors and pharmaceutical firms. The Roots "
            "Party policy unlocks high-value niche markets where Kenya holds natural ecological "
            "advantages, turning underutilized biodiversity into foreign exchange and rural wealth.\n\n"
            "Licensed Venom and Antivenom Biopharma\n"
            "East Africa suffers a severe shortage of affordable, region-specific antivenom, costing "
            "thousands of rural lives and livelihoods every year. Under strict licensing by the Kenya "
            "Wildlife Service (KWS) and the Pharmacy and Poisons Board, we will establish certified "
            "serpentariums and biopharma extraction facilities. Medical-grade snake venom is a high-value "
            "input used globally to manufacture life-saving antivenoms, blood-pressure medications, and "
            "chronic-pain therapies. Local production solves Kenya's antivenom deficit first and exports "
            "purified pharmaceutical inputs to global research labs.\n\n"
            "Regulated Specialty Livestock and Essential Oils\n"
            "Beyond venom, we will scale regulated commercial value chains in apiculture (medical-grade "
            "honey, beeswax, and propolis), certified crocodile and ostrich leather, cold-pressed "
            "avocado and macadamia oils, pyrethrum revival, and native botanical extracts including "
            "moringa, aloe, and baobab. Every value chain will operate under strict veterinary, "
            "environmental, and international traceability standards.\n\n"
            "County Export Processing and Quality Labs\n"
            "To ensure wealth stays in rural and arid counties, we will establish regional ISO-certified "
            "testing laboratories and cold-chain export hubs. Cooperatives and young entrepreneurs will "
            "receive fast-track export licensing, shared extraction equipment, and direct off-take "
            "agreements with European, Middle Eastern, and Asian buyers."
        ),
        "local_impact": (
            "• Creates 60,000+ skilled jobs across ASAL and rural counties in biopharma, apiculture, and agro-processing.\n"
            "• Achieves local antivenom self-sufficiency, cutting rural snakebite mortality and import costs.\n"
            "• Diversifies Kenya's export basket with high-margin pharmaceutical and botanical extracts."
        ),
        "evidence": [
            {
                "country": "Brazil",
                "slug": "brazil-butantan",
                "flag_emoji": "🇧🇷",
                "annual_revenue": "$180M+ Biopharma Output",
                "description": (
                    "Instituto Butantan operates world-class regulated venom collection and antivenom "
                    "production, supplying over 80% of Brazil's antivenom needs while advancing global "
                    "pharmaceutical peptide research."
                ),
            },
            {
                "country": "Australia",
                "slug": "australia-venom",
                "flag_emoji": "🇦🇺",
                "annual_revenue": "$120M+ Medical Value",
                "description": (
                    "Licensed venom facilities such as Venom Supplies partner with CSL Seqirus to "
                    "produce life-saving antivenoms and export high-purity venom compounds to "
                    "international biotech laboratories."
                ),
            },
            {
                "country": "South Africa",
                "slug": "south-africa-niche",
                "flag_emoji": "🇿🇦",
                "annual_revenue": "$160M+ Annual Exports",
                "description": (
                    "Regulated specialty agro-industries—including ostrich leather, rooibos botanicals, "
                    "and certified game-meat exports—generate major rural employment and foreign exchange "
                    "in semi-arid regions."
                ),
            },
            {
                "country": "Thailand",
                "slug": "thailand-biopharma",
                "flag_emoji": "🇹🇭",
                "annual_revenue": "$95M+ Export Value",
                "description": (
                    "The Queen Saovabha Memorial Institute combines regulated reptile farms, regional "
                    "antivenom production, and eco-educational tourism under strict biosecurity standards."
                ),
            },
        ],
    },
    "tourism": {
        "summary": (
            "Transform Kenya into a year-round, 5-million-visitor global destination powered by "
            "47-county cultural circuits, community conservancies, open skies, sports, and MICE tourism."
        ),
        "target_revenue": "KES 600B+ / Year",
        "description": (
            "Kenya possesses one of the richest natural and cultural endowments on earth, yet our "
            "tourism sector remains overly concentrated in a handful of seasonal safari parks and "
            "coastal strips. The Roots Party will reposition Kenya from a seasonal destination into a "
            "year-round, high-spend global hub welcoming over 5 million international visitors annually.\n\n"
            "Beyond the Big Five: 47-County Circuits\n"
            "Every region of Kenya has an untold story. We will invest in targeted marketing and access "
            "infrastructure for under-explored circuits: Turkana's Cradle of Mankind and Lake Turkana "
            "festivals, Western Kenya and the Lake Victoria waterfront, Mount Elgon and Cherangany "
            "highlands, Lamu and Swahili maritime heritage, and Rift Valley volcanic geotourism. "
            "Regional tourism boards will package multi-county itineraries that keep visitor spending "
            "circulating across the entire country.\n\n"
            "Open Skies, Seamless eTA and Hospitality Excellence\n"
            "High aviation taxes and slow entry processes drive travelers to competing hubs. We will "
            "lower regional landing and aviation charges to attract direct long-haul and African "
            "carriers, guarantee 24-hour frictionless digital entry, and establish satellite Kenya "
            "Utalii College campuses in every region to raise service standards across hotels, eco-lodges, "
            "and community homestays.\n\n"
            "Community Conservancies and Revenue Sharing\n"
            "Conservation only succeeds when local communities benefit directly. We will legislate "
            "transparent revenue-sharing formulas guaranteeing communities bordering national parks and "
            "reserves a direct dividend for schools, water, and conservancy ranger jobs.\n\n"
            "Sports, Film and MICE Tourism\n"
            "Kenya's global athletics brand is a multi-billion-shilling asset. We will build accredited "
            "high-altitude sports tourism hubs in Iten, Eldoret, and Nyahururu, introduce competitive "
            "cash rebates for international film productions shot in Kenya, and expand modern "
            "Meetings, Incentives, Conferences, and Exhibitions (MICE) centres in Nairobi, Mombasa, "
            "Kisumu, and Nakuru."
        ),
        "local_impact": (
            "• Grows annual arrivals to 5M+ visitors and expands tourism receipts past KES 600B per year.\n"
            "• Generates 1.2M+ direct and indirect jobs across hospitality, transport, crafts, and guiding.\n"
            "• Delivers guaranteed conservation dividends directly to communities bordering parks."
        ),
        "evidence": [
            {
                "country": "Morocco",
                "slug": "morocco-tourism",
                "flag_emoji": "🇲🇦",
                "annual_revenue": "$10.5B+ Annual Receipts",
                "description": (
                    "Through open-skies aviation agreements, heritage city restoration, and targeted "
                    "hospitality investment, Morocco grew past 14 million annual tourists and made "
                    "tourism a top foreign-exchange earner."
                ),
            },
            {
                "country": "Costa Rica",
                "slug": "costa-rica-ecotourism",
                "flag_emoji": "🇨🇷",
                "annual_revenue": "$4.8B+ Eco-Tourism",
                "description": (
                    "Positioned biodiversity and community-led eco-lodges at the centre of its national "
                    "brand, achieving high per-visitor spend while reversing deforestation."
                ),
            },
            {
                "country": "Rwanda",
                "slug": "rwanda-mice",
                "flag_emoji": "🇷🇼",
                "annual_revenue": "$620M+ Tourism & MICE",
                "description": (
                    "Combined high-value conservation tourism with aggressive MICE conference hosting "
                    "and visa-free African travel to triple tourism receipts within a decade."
                ),
            },
            {
                "country": "South Africa",
                "slug": "south-africa-film-tourism",
                "flag_emoji": "🇿🇦",
                "annual_revenue": "$5.5B+ Visitor Spend",
                "description": (
                    "Uses film-production rebates, culinary routes, and year-round adventure circuits "
                    "to diversify tourism beyond wildlife safaris."
                ),
            },
        ],
    },
    "security": {
        "summary": (
            "Deliver intelligence-led, humane, and well-resourced policing that ends banditry, "
            "protects 24-hour urban commerce, and guarantees constitutional accountability."
        ),
        "target_revenue": "KES 85B+ Economic Protection",
        "description": (
            "Security is the bedrock of economic freedom, investment confidence, and human dignity. "
            "When businesses close at dusk out of fear and pastoralist communities live under siege "
            "from armed bandits, the entire nation pays the price. The Roots Party will replace "
            "reactive, politicized policing with modern, community-anchored, and accountable public safety.\n\n"
            "Police Welfare, Housing and Modernization\n"
            "An underpaid, poorly housed officer cannot deliver professional security. We will overhaul "
            "police welfare with modern housing, comprehensive medical and life insurance, mental health "
            "support, and fair career progression. Every police station will transition to digital "
            "Occurrence Books (OB), body-worn cameras for frontline units, and county forensic "
            "laboratories to ensure prosecutions rely on hard evidence rather than coerced confessions.\n\n"
            "Ending North Rift Banditry and Cattle Rustling\n"
            "Chronic banditry in Baringo, Turkana, West Pokot, Samburu, Laikipia, and Elgeyo Marakwet "
            "is both a security and development failure. We will deploy electronic livestock tagging, "
            "aerial drone surveillance, and permanent rapid-response bases along trafficking corridors—paired "
            "with water, boarding schools, and livestock markets to break the economic incentives of raiding.\n\n"
            "24-Hour Urban Safety and Cyber Resilience\n"
            "To unlock a true 24-hour economy across our cities and towns, we will install solar street "
            "lighting in informal settlements and commercial corridors, integrate municipal CCTV with "
            "modern 999/112 emergency dispatch centres, and strengthen a dedicated national cyber-crime "
            "unit to protect mobile money users, SACCOs, and SMEs from digital fraud.\n\n"
            "Zero Tolerance for Extrajudicial Abuse\n"
            "Constitutional policing builds public trust. We will strengthen the Independent Policing "
            "Oversight Authority (IPOA) with dedicated funding and fast-track prosecution links so "
            "abuses are punished swiftly and law-abiding officers are respected."
        ),
        "local_impact": (
            "• Unlocks safe 24-hour urban commerce across Nairobi, Mombasa, Kisumu, Nakuru, and county towns.\n"
            "• Ends chronic North Rift banditry through combined aerial intelligence, livestock tagging, and local development.\n"
            "• Restores citizen trust through digital policing, improved officer welfare, and independent oversight."
        ),
        "evidence": [
            {
                "country": "Singapore",
                "slug": "singapore-policing",
                "flag_emoji": "🇸🇬",
                "annual_revenue": "Top-5 Global Safety Index",
                "description": (
                    "Combines Neighbourhood Police Centres, rapid digital dispatch, strict anti-corruption "
                    "standards, and high officer pay to achieve one of the world's lowest urban crime rates."
                ),
            },
            {
                "country": "Estonia",
                "slug": "estonia-cyber-security",
                "flag_emoji": "🇪🇪",
                "annual_revenue": "99% Digital Services Protected",
                "description": (
                    "Built a world-leading national cyber-defence and digital-policing framework that "
                    "secures mobile banking, e-governance, and small business transactions."
                ),
            },
            {
                "country": "Rwanda",
                "slug": "rwanda-community-safety",
                "flag_emoji": "🇷🇼",
                "annual_revenue": "24-Hour Urban Security",
                "description": (
                    "Invested in community policing, street lighting, and strict police discipline, "
                    "turning Kigali into one of Africa's safest cities for residents and investors."
                ),
            },
            {
                "country": "United Kingdom",
                "slug": "uk-police-oversight",
                "flag_emoji": "🇬🇧",
                "annual_revenue": "Body-Worn Evidence Standard",
                "description": (
                    "Standardized body-worn video, independent oversight (IOPC), and forensic policing "
                    "to reduce complaints and improve courtroom conviction rates."
                ),
            },
        ],
    },
    "health": {
        "summary": (
            "Guarantee universal preventive healthcare, stock every county dispensary, expand local "
            "pharmaceutical manufacturing, and end catastrophic medical debt for Kenyan families."
        ),
        "target_revenue": "KES 120B+ Healthcare Savings",
        "description": (
            "No Kenyan family should ever sell their land or rely on WhatsApp fundraisers to survive "
            "a treatable illness. Our current healthcare system spends too much on late-stage emergencies "
            "and imported drugs while rural dispensaries lack basic antibiotics and gloves. The Roots "
            "Party will rebuild Kenyan healthcare from the village dispensary upward.\n\n"
            "Primary Care First: Stocked Dispensaries and Paid CHPs\n"
            "Over 70% of Kenya's disease burden is preventable or treatable at Level 2 and Level 3 "
            "facilities. We will digitize public medical supply chains—overhauling KEMSA for radical "
            "transparency and last-mile tracking—so every dispensary has uninterrupted essential "
            "medicines. Community Health Promoters (CHPs) will receive a guaranteed, timely monthly "
            "stipend and diagnostic kits to catch hypertension, diabetes, malaria, and maternal risks early.\n\n"
            "Local Pharmaceutical and Medical Supply Sovereignty\n"
            "Kenya imports over 70% of its medicines despite having trained pharmacists and chemists. "
            "We will offer tax incentives, fast-track PPB approvals, and guaranteed public procurement "
            "off-take for Kenyan manufacturers producing essential generics, IV fluids, surgical consumables, "
            "vaccines, and antivenoms—slashing drug costs by up to 40% while creating skilled jobs.\n\n"
            "Regional Cancer, Dialysis and Mental Health Centres\n"
            "Patients should not have to travel hundreds of kilometres to Nairobi for oncology or kidney "
            "care. We will equip regional Level 5 referral hospitals with fully staffed cancer screening, "
            "chemotherapy, radiotherapy, and dialysis units, and integrate free mental health and "
            "addiction-recovery clinics into every county referral hospital.\n\n"
            "Fraud-Proof Universal Health Financing\n"
            "We will enforce a single, transparent digital health pool with automated biometric claims "
            "verification, eliminating ghost-facility billing and guaranteeing zero out-of-pocket "
            "charges for maternal, child, and emergency trauma care."
        ),
        "local_impact": (
            "• Eliminates essential drug stock-outs across Level 2–4 county health facilities.\n"
            "• Cuts household out-of-pocket medical spending and ends medical-bill fundraising.\n"
            "• Brings functional cancer, dialysis, and mental health care to every regional referral hospital."
        ),
        "evidence": [
            {
                "country": "Rwanda",
                "slug": "rwanda-mutuelles",
                "flag_emoji": "🇷🇼",
                "annual_revenue": "90%+ Population Coverage",
                "description": (
                    "Community-based health insurance (Mutuelles de Santé) paired with salaried community "
                    "health workers drastically cut maternal and child mortality nationwide."
                ),
            },
            {
                "country": "India",
                "slug": "india-pharma-hub",
                "flag_emoji": "🇮🇳",
                "annual_revenue": "$27B+ Pharma Exports",
                "description": (
                    "Strategic industrial policy turned India into the 'pharmacy of the world', cutting "
                    "domestic medicine prices by over 60% while building a massive export industry."
                ),
            },
            {
                "country": "Thailand",
                "slug": "thailand-ucs",
                "flag_emoji": "🇹🇭",
                "annual_revenue": "99% Universal Coverage",
                "description": (
                    "Thailand's Universal Coverage Scheme eliminated catastrophic health expenditure for "
                    "low-income households by investing heavily in district primary hospitals."
                ),
            },
            {
                "country": "Cuba",
                "slug": "cuba-preventive-care",
                "flag_emoji": "🇨🇺",
                "annual_revenue": "Preventive Care Leader",
                "description": (
                    "Prioritized neighbourhood primary-care clinics and local biotech manufacturing, "
                    "achieving high life expectancy at a fraction of Western healthcare costs."
                ),
            },
        ],
    },
    "infrastructure": {
        "summary": (
            "Build productive infrastructure that lowers the cost of living: farm-to-market roads, "
            "40% cheaper green industrial power, county irrigation, and nationwide high-speed fiber."
        ),
        "target_revenue": "KES 250B+ Productivity Gain",
        "description": (
            "For years, Kenya borrowed heavily for overpriced flagship projects while farmers watched "
            "harvests rot on impassable mud roads and factories shut down under Africa's highest "
            "electricity tariffs. The Roots Party infrastructure doctrine is simple: every shilling "
            "spent on concrete, wires, and pipes must directly lower the cost of Kenyan production.\n\n"
            "Farm-to-Market Roads and Freight Rail Integration\n"
            "We will audit and cap per-kilometre road construction costs using open international "
            "benchmarks, ending inflated contractor variations. Priority funding will shift to paving "
            "rural feeder roads linking agricultural zones to major highways, and completing seamless "
            "rail freight connectivity from Naivasha to Kisumu and Malaba so manufacturers move bulk "
            "cargo cheaply.\n\n"
            "Affordable, Reliable Green Industrial Power\n"
            "Expensive electricity is killing Kenyan manufacturing and SMEs. We will aggressively expand "
            "base-load geothermal power across Olkaria, Menengai, and Baringo-Silali, deploy county "
            "solar mini-grids in off-grid areas, and audit and renegotiate punitive Independent Power "
            "Producer (IPP) contracts to cut industrial and household power tariffs by up to 40%.\n\n"
            "Water Security and Irrigated Agriculture\n"
            "Kenya cannot keep losing billions every time rains fail. We will construct county-level "
            "water pans, sand dams, and solar-powered drip irrigation schemes across ASAL and Rift "
            "Valley food baskets, while upgrading aging urban water pipes to slash non-revenue water losses.\n\n"
            "Digital Highways and Last-Mile Fiber\n"
            "High-speed internet is now as essential as electricity. We will complete last-mile fiber "
            "and public Wi-Fi connectivity to every market centre, TVET institution, and health facility "
            "to power e-commerce, digital services, and county innovation."
        ),
        "local_impact": (
            "• Cuts industrial and household electricity costs by up to 40% through geothermal expansion and IPP reform.\n"
            "• Reduces agricultural post-harvest losses by 50% via all-weather farm-to-market roads and cold hubs.\n"
            "• Transitions arid and semi-arid counties to year-round solar-irrigated food production."
        ),
        "evidence": [
            {
                "country": "Ethiopia",
                "slug": "ethiopia-cheap-power",
                "flag_emoji": "🇪🇹",
                "annual_revenue": "$0.03–0.05/kWh Industrial Power",
                "description": (
                    "Massive renewable energy investment delivered among the lowest industrial power "
                    "tariffs in Africa, attracting textile, agro-processing, and manufacturing parks."
                ),
            },
            {
                "country": "Morocco",
                "slug": "morocco-solar-logistics",
                "flag_emoji": "🇲🇦",
                "annual_revenue": "Top African Port & Solar Hub",
                "description": (
                    "Paired the Noor solar complex with the Tangier-Med logistics corridor and rail links, "
                    "turning Morocco into a premier automotive and export manufacturing base."
                ),
            },
            {
                "country": "South Korea",
                "slug": "south-korea-broadband",
                "flag_emoji": "🇰🇷",
                "annual_revenue": "98%+ High-Speed Fiber",
                "description": (
                    "Treated nationwide broadband as core public infrastructure, catalyzing a globally "
                    "dominant tech, digital-commerce, and creative economy."
                ),
            },
            {
                "country": "China",
                "slug": "china-rural-roads",
                "flag_emoji": "🇨🇳",
                "annual_revenue": "4M+ km Rural Roads",
                "description": (
                    "Connected virtually every rural village to paved roads and cold-chain logistics, "
                    "lifting hundreds of millions of smallholder farmers into national supply chains."
                ),
            },
        ],
    },
    "education": {
        "summary": (
            "Build a skills-first, debt-free education system with fully funded schools, modern "
            "constituency TVETs, universal school meals, and fair, accessible university financing."
        ),
        "target_revenue": "KES 150B+ Human Capital Return",
        "description": (
            "Education should be the great equalizer that turns talent into national prosperity—not "
            "a source of crushing household fees and unemployed graduates. The Roots Party will align "
            "Kenya's schools, technical colleges, and universities with the real demands of a modern "
            "industrial and digital economy.\n\n"
            "Fixing CBC and Fully Funding Public Schools\n"
            "Curriculum reform fails without resources. We will disburse school capitation in full "
            "before each term begins, build equipped science laboratories and practical workshops in "
            "every junior secondary school, hire permanent teachers to close staffing deficits, and "
            "roll out a universal school feeding programme using locally sourced county farm produce.\n\n"
            "TVET Renaissance and Paid Apprenticeships\n"
            "Kenya needs skilled welders, solar technicians, CNC machinists, food processors, nurses, "
            "and software builders. We will re-equip constituency Technical and Vocational Education "
            "and Training (TVET) centres with modern industry machinery and introduce payroll tax "
            "credits for companies that offer paid 12-month apprenticeships to TVET graduates.\n\n"
            "Fair, Accessible University Financing\n"
            "No qualified Kenyan student should drop out of university because of opaque funding bands. "
            "We will establish a transparent, means-tested scholarship and income-contingent loan "
            "framework where graduates only begin modest repayments once they earn above a dignified "
            "living threshold.\n\n"
            "AI, Coding and Financial Literacy\n"
            "Starting in upper primary and junior secondary, every public school learner will gain "
            "hands-on exposure to coding, practical digital tools, entrepreneurship, and financial "
            "literacy so Kenyan youth compete confidently in the global economy."
        ),
        "local_impact": (
            "• Guarantees on-time school capitation, equipped junior secondary labs, and universal school meals.\n"
            "• Modernizes TVETs across all 290 constituencies with direct industry apprenticeship pathways.\n"
            "• Replaces exclusionary university fee bands with fair, income-contingent financing."
        ),
        "evidence": [
            {
                "country": "Germany",
                "slug": "germany-dual-tvet",
                "flag_emoji": "🇩🇪",
                "annual_revenue": "Under 6% Youth Unemployment",
                "description": (
                    "Germany's Dual Vocational System pairs classroom training with paid factory and "
                    "enterprise apprenticeships, keeping youth unemployment among the lowest in the world."
                ),
            },
            {
                "country": "Finland",
                "slug": "finland-public-schools",
                "flag_emoji": "🇫🇮",
                "annual_revenue": "Global #1 Equity Benchmark",
                "description": (
                    "Invested in teacher training, universal free school meals, and well-resourced local "
                    "public schools so a child's postcode never limits their future."
                ),
            },
            {
                "country": "Singapore",
                "slug": "singapore-skillsfuture",
                "flag_emoji": "🇸🇬",
                "annual_revenue": "Lifelong Technical Upskilling",
                "description": (
                    "Continuous technical training through polytechnics and SkillsFuture credits rapidly "
                    "upgraded its workforce into high-value manufacturing and technology."
                ),
            },
            {
                "country": "South Korea",
                "slug": "south-korea-stem",
                "flag_emoji": "🇰🇷",
                "annual_revenue": "STEM Industrial Leap",
                "description": (
                    "Aligned secondary technical high schools and university research with export "
                    "industries, transforming a low-income agrarian economy into a global tech leader."
                ),
            },
        ],
    },
    "accountability": {
        "summary": (
            "End public looting through real-time open contracting, fast-track corruption courts, "
            "automatic asset recovery, and protected whistleblower rewards—saving KES 300B+ annually."
        ),
        "target_revenue": "KES 300B+ Leakages Recovered",
        "description": (
            "Kenya does not have a revenue problem; Kenya has a theft and impunity problem. Independent "
            "estimates show hundreds of billions of shillings lost every year to inflated tenders, "
            "ghost projects, and kickbacks—money that should fund hospitals, roads, and debt reduction. "
            "The Roots Party will make stealing public funds impossible to hide and ruinous to attempt.\n\n"
            "Open Contracting and Live Public Ledger\n"
            "Sunlight is the strongest disinfectant. Every national and county procurement—from tender "
            "specifications and competing bids to beneficial owners, unit prices, and milestone payments—will "
            "be published in real time on a public digital portal. Any citizen, journalist, or auditor "
            "will immediately see when a ministry tries to buy a pencil or a kilometre of road above "
            "market price.\n\n"
            "Fast-Track Anti-Corruption Courts and Asset Forfeiture\n"
            "Endless court injunctions have turned grand corruption into a low-risk enterprise. We will "
            "resource dedicated anti-corruption benches with strict 6-month trial timelines, enforce "
            "mandatory annual lifestyle audits for all senior state and county officers, and freeze "
            "unexplained assets immediately upon indictment.\n\n"
            "Whistleblower Protection and Reward Fund\n"
            "Insiders often know first when public money is being siphoned. We will enact ironclad "
            "whistleblower protection laws paired with a statutory reward of up to 5% of recovered "
            "stolen funds for verified disclosures.\n\n"
            "Debt Transparency and Executive Austerity\n"
            "All sovereign loan agreements and PPP contracts will be tabled in Parliament and published "
            "online before signing. We will slash wasteful executive convoys, foreign-travel allowances, "
            "and duplicate state parastatals, enforcing Auditor-General recommendations within 90 days."
        ),
        "local_impact": (
            "• Recovers and prevents KES 300B+ annually in procurement inflation and budget leakages.\n"
            "• Ends punitive over-taxation on citizens by plugging theft instead of raising levies.\n"
            "• Guarantees real-time citizen visibility into every national and county tender."
        ),
        "evidence": [
            {
                "country": "Singapore",
                "slug": "singapore-cpib",
                "flag_emoji": "🇸🇬",
                "annual_revenue": "Top-5 Cleanest Governance",
                "description": (
                    "An fiercely independent Corrupt Practices Investigation Bureau (CPIB), swift courts, "
                    "and zero political interference turned Singapore from graft-ridden to a global benchmark."
                ),
            },
            {
                "country": "Ukraine",
                "slug": "ukraine-prozorro",
                "flag_emoji": "🇺🇦",
                "annual_revenue": "$6B+ Saved via Prozorro",
                "description": (
                    "The open-source Prozorro e-procurement platform made every public bid visible online, "
                    "cutting tender prices by 10–20% and saving billions in public funds."
                ),
            },
            {
                "country": "Estonia",
                "slug": "estonia-egov",
                "flag_emoji": "🇪🇪",
                "annual_revenue": "2% GDP Saved Annually",
                "description": (
                    "End-to-end digital public registries and auditable logs virtually eliminated petty "
                    "bribery and backroom tender manipulation."
                ),
            },
            {
                "country": "Botswana",
                "slug": "botswana-dcec",
                "flag_emoji": "🇧🇼",
                "annual_revenue": "Africa's Governance Leader",
                "description": (
                    "Strong institutional checks, disciplined mineral-revenue management, and an independent "
                    "anti-corruption directorate protected national wealth for public infrastructure."
                ),
            },
        ],
    },
    "move-capital": {
        "summary": (
            "Decongest Nairobi and unlock Northern Kenya by establishing a master-planned, green "
            "administrative capital in Isiolo while reclaiming Nairobi as Africa's commercial hub."
        ),
        "target_revenue": "KES 400B+ Regional GDP Boost",
        "description": (
            "Nairobi was designed for a fraction of its current population. Today, severe traffic "
            "gridlock costs the economy over KES 100 billion every year in lost productivity and fuel, "
            "while housing, water, and sewer infrastructure strain under unsustainable pressure. At the "
            "same time, vast regions of Northern and Eastern Kenya remain economically marginalized. "
            "The Roots Party will separate Kenya's administrative capital from its commercial capital.\n\n"
            "Why Isiolo: Kenya's Geographic and LAPSSET Heart\n"
            "Located near Kenya's exact geographic centre, Isiolo already sits at the junction of the "
            "LAPSSET transport corridor, boasts an international airport, and offers expansive public "
            "land suitable for a green, solar-powered, master-planned administrative city. Locating "
            "national government in Isiolo brings public administration closer to every region of the "
            "Republic.\n\n"
            "Phased, Debt-Disciplined Relocation Over 10 Years\n"
            "This transition will not be financed with reckless sovereign debt. Relocation will proceed "
            "in disciplined phases over 10 years—starting with key ministries and Parliament—financed "
            "through public-land value capture, long-term PPP infrastructure concessions, and the "
            "redevelopment of prime surplus government parcels in Nairobi.\n\n"
            "Reclaiming Nairobi as Africa's Financial and Tech Hub\n"
            "Moving administrative bureaucracy out of Nairobi CBD and Upper Hill frees prime land for "
            "affordable urban housing, modern commuter rail, green public parks, and regional "
            "corporate, diplomatic, and fintech headquarters—allowing Nairobi to breathe and thrive.\n\n"
            "Catalysing Northern and Eastern Kenya\n"
            "A new administrative hub will anchor universities, referral hospitals, agro-processing "
            "parks, and logistics centres across Isiolo, Meru, Laikipia, Samburu, Marsabit, and "
            "Garissa—turning historical neglect into a new engine of national prosperity."
        ),
        "local_impact": (
            "• Cuts Nairobi's KES 100B+ annual traffic-congestion losses and eases housing and water pressure.\n"
            "• Creates 250,000+ construction, urban-planning, hospitality, and service jobs in Northern Kenya.\n"
            "• Balances national development by anchoring infrastructure along the LAPSSET corridor."
        ),
        "evidence": [
            {
                "country": "Nigeria",
                "slug": "nigeria-abuja",
                "flag_emoji": "🇳🇬",
                "annual_revenue": "Balanced Dual-Hub Growth",
                "description": (
                    "Relocated the federal capital to centrally positioned Abuja while Lagos flourished "
                    "into Africa's largest commercial, fintech, and creative powerhouse."
                ),
            },
            {
                "country": "Brazil",
                "slug": "brazil-brasilia",
                "flag_emoji": "🇧🇷",
                "annual_revenue": "Interior Economic Boom",
                "description": (
                    "Building Brasília in the central highlands opened up Brazil's interior to highways, "
                    "modern agribusiness, and balanced regional population growth."
                ),
            },
            {
                "country": "Tanzania",
                "slug": "tanzania-dodoma",
                "flag_emoji": "🇹🇿",
                "annual_revenue": "Phased Central Relocation",
                "description": (
                    "Successfully shifted ministries and Parliament to centrally located Dodoma, easing "
                    "pressure on Dar es Salaam's port and commercial district."
                ),
            },
            {
                "country": "Egypt",
                "slug": "egypt-new-capital",
                "flag_emoji": "🇪🇬",
                "annual_revenue": "Modern Smart-City Model",
                "description": (
                    "Built a dedicated administrative district outside congested Cairo using land-value "
                    "financing to modernize government operations and public transit."
                ),
            },
        ],
    },
    "youth-employment": {
        "summary": (
            "Unlock 1 million+ dignified youth jobs through 290 constituency digital hubs, flexible "
            "shift-based 4-day workweek pilots, 3-year startup tax holidays, and creative-economy reform."
        ),
        "target_revenue": "1M+ New Dignified Jobs",
        "description": (
            "Over 75% of Kenya's population is under 35. Our youth are educated, creative, digitally "
            "native, and hungry to build—yet millions are trapped in underemployment or forced abroad "
            "in search of dignity. The Roots Party rejects token handouts; we will build an economy "
            "where young Kenyans produce, innovate, and own wealth.\n\n"
            "24-Hour Economy and Flexible 4-Day Workweek Pilots\n"
            "Modern productivity is measured by output, not hours wasted in traffic. We will introduce "
            "structured 4-day shift workweek pilots in public and service sectors alongside incentives "
            "for 24-hour urban commerce—allowing businesses to run multiple shifts, hire more young "
            "Kenyans, and improve work-life balance and mental wellbeing.\n\n"
            "290 Constituency Digital Hubs and Global Remote Work\n"
            "We will equip a solar-powered, fiber-connected digital hub in every single constituency "
            "offering free practical training in software engineering, AI data annotation, cloud "
            "support, digital marketing, and BPO services. Combined with frictionless global payment "
            "rails, Kenya will capture billions in global remote-work earnings.\n\n"
            "Youth Production Fund and 3-Year Startup Tax Holidays\n"
            "Young founders should not be crushed by taxes before their first profit. Registered "
            "youth-owned manufacturing, agro-processing, and tech startups will enjoy a 3-year "
            "corporate income tax holiday, single-window licensing, and access to low-interest, "
            "non-collateralized enterprise credit linked to cooperative off-take contracts.\n\n"
            "Creative, Sports and Gig-Economy Dignity\n"
            "We will clean up royalty collection societies so Kenyan musicians, filmmakers, and content "
            "creators keep what they earn, build county sports academies, and establish fair social "
            "protection, affordable insurance, and SACCO credit for boda-boda riders and gig workers."
        ),
        "local_impact": (
            "• Creates 1M+ dignified jobs across digital services, agro-processing, manufacturing, and the creative economy.\n"
            "• Equips 290 constituency digital hubs linking young Kenyans directly to global remote work.\n"
            "• Grants 3-year tax holidays and zero-harassment licensing to youth-led startups."
        ),
        "evidence": [
            {
                "country": "Philippines",
                "slug": "philippines-bpo",
                "flag_emoji": "🇵🇭",
                "annual_revenue": "$35B+ Digital & BPO Exports",
                "description": (
                    "Leveraged English proficiency, tech hubs, and tax incentives to employ over 1.7 "
                    "million young professionals in global BPO, IT, and remote digital services."
                ),
            },
            {
                "country": "Iceland",
                "slug": "iceland-workweek",
                "flag_emoji": "🇮🇸",
                "annual_revenue": "Higher Productivity & Wellbeing",
                "description": (
                    "Nationwide shorter-workweek trials maintained or improved service output while "
                    "dramatically reducing worker burnout and expanding shift employment."
                ),
            },
            {
                "country": "India",
                "slug": "india-startup",
                "flag_emoji": "🇮🇳",
                "annual_revenue": "115,000+ Registered Startups",
                "description": (
                    "Startup India's 3-year tax holidays, simplified registration, and digital public "
                    "payment rails unleashed one of the world's fastest-growing youth startup ecosystems."
                ),
            },
            {
                "country": "South Africa",
                "slug": "south-africa-yes",
                "flag_emoji": "🇿🇦",
                "annual_revenue": "150,000+ Paid Youth Placements",
                "description": (
                    "The Youth Employment Service (YES) incentivizes private firms to host paid 12-month "
                    "youth placements, turning first-time job seekers into permanent employees."
                ),
            },
        ],
    },
}


class Command(BaseCommand):
    help = "Seed rich, Kenya-specific policy briefs and Global Proof evidence for the 9 non-cannabis manifesto items."

    @transaction.atomic
    def handle(self, *args, **options):
        updated_items = 0
        total_evidence = 0

        for slug, data in BRIEFS.items():
            item = ManifestoItem.objects.filter(slug=slug).first()
            if not item:
                self.stdout.write(self.style.WARNING(f"Skipped missing slug: {slug}"))
                continue

            item.summary = data["summary"]
            item.target_revenue = data["target_revenue"]
            item.description = data["description"]
            item.local_impact = data["local_impact"]
            item.save(update_fields=["summary", "target_revenue", "description", "local_impact"])
            updated_items += 1

            # Replace evidence cleanly with curated, verified Global Proof entries
            item.evidence.all().delete()
            for ev in data["evidence"]:
                ManifestoEvidence.objects.create(
                    item=item,
                    country=ev["country"],
                    slug=ev["slug"],
                    flag_emoji=ev["flag_emoji"],
                    annual_revenue=ev["annual_revenue"],
                    description=ev["description"],
                )
                total_evidence += 1

            self.stdout.write(
                self.style.SUCCESS(
                    f"Updated [{slug}] {item.title} ({len(item.description)} chars, {len(data['evidence'])} Global Proof cards)"
                )
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Done: updated {updated_items} manifesto briefs and seeded {total_evidence} Global Proof entries (marijuana untouched)."
            )
        )
