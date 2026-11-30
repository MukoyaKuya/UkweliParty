import re
from django.core.management.base import BaseCommand
from core.models import Constituency


# Bespoke, research-backed Issue -> Solution profiles for Nairobi's 17 constituencies
NAIROBI_PROFILES = {
    'dagoretti-north': {
        'description': (
            "Dagoretti North spans both high-density commercial hubs (Kilimani, Kileleshwa, Lavington) and bustling "
            "working-class wards (Kawangware, Gatina). Rapid high-rise rezoning has overwhelmed legacy storm drains "
            "(causing flash floods on corridors like Ole Dume Road), while Kawangware and Gatina battle riparian "
            "flooding and chronic water rationing."
        ),
        'economic_focus': (
            "Aligning Kilimani's high-growth commercial economy with Kawangware and Gatina's SMEs by modernizing "
            "fresh-produce markets, enforcing infrastructure-backed zoning, and unlocking zero-tax youth tech and artisan hubs."
        ),
        'key_priorities': "\n".join([
            "Storm Water Drainage & Flood Control: Issue — High-rise runoff floods Kilimani/Ole Dume Road while blocked drains flood Kawangware and Gatina riverbanks. Solution — Desilt all clogged culverts, expand storm water trunk drains, and enforce mandatory on-site storm retention for new developments.",
            "Zoning & Sewer Capacity Enforcement: Issue — Uncontrolled high-rise densification has outpaced legacy water and sewer pipes. Solution — Tie building approvals strictly to upgraded sewer/water capacity and reclaim encroached riparian reserves.",
            "Reliable Piped Water Supply: Issue — Erratic NCWSC rationing leaves Kawangware and Dagoretti dependent on costly informal water vendors. Solution — Rehabilitate distribution lines, install metered community reservoirs, and curb illegal pipeline tapping.",
            "Kawangware & Gatina Market Modernization: Issue — Overcrowded, mud-prone markets hurt traders and food hygiene. Solution — Build raised, storm-drained market stalls with cold storage, clean water, and fair single-permit licensing.",
            "Youth Unemployment & Digital Hubs: Issue — Thousands of skilled graduates and young people across Kawangware, Gatina, Kilimani, and Kabiro lack formal employment, workspaces, and high-speed connectivity. Solution — Establish free, solar-backed community digital hubs in every ward equipped with high-speed fibre, workstations, and mentorship so youth can build digital solutions, freelance globally, and offer digital services locally.",
            "Crime & Neighbourhood Security: Issue — Muggings, break-ins, and nighttime insecurity across Kawangware, Kabiro, Gatina, and surrounding wards threaten residents and small businesses, worsened by dark streets and stretched policing. Solution — Introduce well-staffed and fully equipped police posts in wards like Kabiro, build a new modern, well-equipped police station in Kawangware, and install solar streetlights fitted with CCTV surveillance cameras across key roads and estate corridors.",
        ]),
    },
    'dagoretti-south': {
        'description': (
            "Dagoretti South — covering Mutu-ini, Ngand'o, Riruta, Uthiru/Ruthimitu, and Waithaka — hosts Nairobi's "
            "major livestock and slaughterhouse cluster alongside growing residential estates. Residents face severe "
            "water rationing, abattoir effluent polluting river tributaries, land-grabbing threats, and muddy feeder roads."
        ),
        'economic_focus': (
            "Upgrading the Dagoretti slaughterhouse cluster into a clean, biogas-powered export meat and leather hub "
            "while supporting peri-urban industrial hemp and greenhouse horticulture."
        ),
        'key_priorities': "\n".join([
            "Abattoir Waste-to-Biogas & River Clean-Up: Issue — Untreated blood and paunch manure from local slaughterhouses pollute Nairobi River tributaries and trigger NEMA closures. Solution — Scale biogas digesters (modeled on Nyongara) to convert abattoir waste into clean electricity, hot water, and organic fertilizer.",
            "Drainage Clearing & Storm Water System: Issue — Blocked roadside trenches flood Waithaka, Riruta Satellite, and Uthiru during rains. Solution — Desilt existing channels and construct lined storm water drains along all ward feeder roads.",
            "End Chronic Water Rationing: Issue — Pumping station outages and distribution deficits leave Riruta, Waithaka, and Uthiru dry for days. Solution — Install solar-backed booster pumps, expand NCWSC lines, and sink regulated community boreholes.",
            "Protect Public Land & Stop Forced Displacement: Issue — Irregular land allocations and opaque redevelopment threaten residents and traders. Solution — Conduct a public land audit, issue secure title deeds, and mandate community consent on housing projects.",
        ]),
    },
    'westlands': {
        'description': (
            "Westlands combines Nairobi's premier corporate and diplomatic core (Westlands, Parklands, Kitisuru) with "
            "high-density working communities in Kangemi and Githogoro. Over-densification has triggered severe "
            "localized flooding (e.g., Ojijo Road/Parklands), while Kangemi struggles with sanitation, water gaps, and congestion."
        ),
        'economic_focus': (
            "Positioning Westlands as East Africa's Green Finance and Hemp-Tech headquarters while formalizing "
            "Kangemi's informal trade corridors with affordable credit and clean market infrastructure."
        ),
        'key_priorities': "\n".join([
            "Drainage Clearing & Storm Water Overhaul: Issue — Rapid high-rise growth has overwhelmed legacy drains, submerging roads in Parklands, Ojijo Road, and Kangemi. Solution — Re-engineer high-capacity storm water culverts, clear blockages quarterly, and enforce permeable paving.",
            "Kangemi & Githogoro Dignity Upgrade: Issue — Informal pockets lack proper sewerage, street lighting, and safe walkways. Solution — Extend trunk sewer connections, install solar streetlights, and upgrade Kangemi Market.",
            "Karura Forest & Riparian Protection: Issue — Encroachment along urban rivers and green buffers worsens flooding and air quality. Solution — Enforce zero-tolerance riparian protection and fund community eco-stewards.",
            "Youth Digital & Corporate Linkages: Issue — Local youth in Kangemi and Mountain View are locked out of nearby corporate jobs. Solution — Partner with Westlands tech and hospitality firms for paid apprenticeships and ward coding hubs.",
        ]),
    },
    'langata': {
        'description': (
            "Lang'ata — spanning South C, Nairobi West, Karen, Mugumoini, and Nyayo Highrise — borders Nairobi "
            "National Park and sits along the Ngong River and Nairobi Dam basin. Estates in South C and Lang'ata "
            "suffer chronic seasonal flooding, riparian encroachment, and recurring water pipeline shutdowns."
        ),
        'economic_focus': (
            "Growing sustainable eco-tourism, hospitality SMEs, and green aviation/logistics enterprises around "
            "Nairobi National Park and Wilson Airport."
        ),
        'key_priorities': "\n".join([
            "Ngong River & South C Flood Defense: Issue — Overflowing rivers and clogged drains submerge South C, Nairobi West, and Lang'ata access roads every rainy season. Solution — Desilt the Nairobi Dam basin, reclaim blocked Ngong River waterways, and build high-capacity storm water drainage.",
            "Water Security & Anti-Vandalism: Issue — Pipeline vandalism and trunk line breaks plunge South C, Highrise, and Nairobi West into dry spells. Solution — Replace aging pipes, add redundant storage tanks, and deploy smart leak detection.",
            "Eco-Tourism & Park Buffer Protection: Issue — Unplanned encroachment threatens Nairobi National Park's ecological corridor. Solution — Protect buffer zones and train Lang'ata youth as certified conservation guides and hospitality entrepreneurs.",
            "Lang'ata Road Commuter & Sports Upgrade: Issue — Peak-hour gridlock and neglected public grounds limit quality of life. Solution — Build safe cycling/pedestrian corridors and rehabilitate community sports complexes.",
        ]),
    },
    'kibra': {
        'description': (
            "Kibra — across Laini Saba, Lindi, Makina, Woodley, and Sarang'ombe — is home to resilient grassroots "
            "entrepreneurs and workers. Residents battle unsafe drinking water, open waste-choked drains, overflowing "
            "pit latrines, and anxiety over top-down housing displacements."
        ),
        'economic_focus': (
            "Unlocking Kibra's tailoring, recycling, artisan, and creative industries through a dedicated Hustler "
            "Capital Fund, cooperative workshops, and zero-harassment trading zones."
        ),
        'key_priorities': "\n".join([
            "Drainage Clearing & Storm Water Sanitation: Issue — Open, garbage-choked drains and overflowing pit latrines create severe public health hazards during rains. Solution — Construct lined storm water channels, expand ablution blocks, and deploy youth-owned waste-to-biogas teams.",
            "Safe, Affordable Piped Water: Issue — Water cartels and contaminated lines force families to pay inflated prices for unsafe water. Solution — Install prepaid public NCWSC water ATMs and rehabilitate ward distribution pipes.",
            "In-Situ, Non-Displacement Housing: Issue — Residents fear eviction under top-down redevelopment schemes. Solution — Guarantee secure tenure and build phased, solar-powered hempcrete social housing with residents prioritized first.",
            "Free Ward TVET & Creative Hubs: Issue — High youth unemployment fuels insecurity despite immense local talent. Solution — Expand free vocational training in solar tech, garment production, and digital media.",
        ]),
    },
    'starehe': {
        'description': (
            "Starehe is the commercial and administrative heart of Kenya — covering Nairobi CBD, Ngara, Pangani, "
            "Ziwani/Kariokor, Landimawe, and Nairobi South. Key challenges include clogged CBD storm drains, garbage "
            "backlogs, hawker clashes, unequal bylaw enforcement, and delayed county bills hurting local SMEs."
        ),
        'economic_focus': (
            "Creating a fair, 24-hour CBD economy with designated night markets, modernizing Kariokor Jua Kali "
            "clusters, and clearing county pending bills to restore SME liquidity."
        ),
        'key_priorities': "\n".join([
            "CBD & Ngara Storm Water Drainage Overhaul: Issue — Blocked underground drains turn downtown streets and Ngara into flood zones after brief showers. Solution — Schedule mechanized monthly desilting and modernize storm water outfalls across CBD, Pangani, and Nairobi South.",
            "Hawker Dignity & 24-Hour Trade Zones: Issue — Arbitrary arrests, confiscations, and unequal enforcement crush small traders. Solution — Designate lighted, clean pedestrian trading corridors with a single affordable annual permit.",
            "Kariokor & Jua Kali Industrial Upgrade: Issue — Leather and metal artisans lack reliable three-phase power and export access. Solution — Build common-user manufacturing workshops and link cooperatives to regional buyers.",
            "Fair Governance & SME Bill Clearance: Issue — Nairobi's backlog of pending bills starves local contractors and suppliers. Solution — Audit and ring-fence prompt payment timelines and enforce equal parking/bylaw rules for leaders and citizens alike.",
        ]),
    },
    'kamukunji': {
        'description': (
            "Kamukunji — home to Eastleigh, Gikomba, Muthurwa, Pumwani, and California — is East Africa's busiest "
            "wholesale and informal manufacturing hub. Traders and residents face recurring Gikomba market fires, "
            "Eastleigh building safety collapses, blocked storm drains, and severe congestion."
        ),
        'economic_focus': (
            "Transforming Gikomba and Eastleigh into fire-safe, structurally compliant regional trade and textile "
            "export powerhouses."
        ),
        'key_priorities': "\n".join([
            "Gikomba Fire-Safe Reconstruction: Issue — Recurring fires wipe out billions in trader stock due to wooden stalls and blocked fire-engine lanes. Solution — Build permanent, fire-rated multi-storey stalls with pressurized hydrants, clear access lanes, and micro-insurance.",
            "Eastleigh Building Safety & Inspection: Issue — Weak construction oversight has led to fatal building collapses and delayed rescues. Solution — Mandate independent structural audits, public approval registries, and rapid-response rescue equipment.",
            "Drainage Clearing & Storm Water System: Issue — Clogged drains and uncollected garbage flood Eastleigh avenues, Muthurwa, and Pumwani. Solution — Unblock trunk culverts, enforce daily waste collection, and complete storm water drainage along commercial corridors.",
            "Pumwani Maternal & Community Health: Issue — High population density strains maternity and emergency clinics. Solution — Modernize Pumwani Maternity and equip ward dispensaries with 24/7 staffing and supplies.",
        ]),
    },
    'kasarani': {
        'description': (
            "Kasarani — spanning Clay City, Mwiki, Kasarani, Njiru, and Ruai — is experiencing explosive residential "
            "growth that has far outpaced water, sewerage, and road infrastructure. Residents endure chronic water "
            "rationing, impassable muddy feeder roads in Mwiki and Ruai, and garbage backlogs."
        ),
        'economic_focus': (
            "Monetizing the sports and events economy around Kasarani Stadium while unlocking light manufacturing, "
            "recycling, and peri-urban agribusiness in Ruai and Njiru."
        ),
        'key_priorities': "\n".join([
            "Drainage Clearing & Storm Water System: Issue — Rapid construction without drainage floods Mwiki, Kasarani, Njiru, and Ruai roads every rainy season. Solution — Clear blocked culverts and construct lined storm water channels integrated with upgraded feeder roads.",
            "Ruai & Njiru Water and Sewer Expansion: Issue — Chronic NCWSC water rationing and unsewered estates drive up living costs and health risks. Solution — Expand trunk piped water and connect growing Ruai/Njiru estates to the Ruai sewerage network.",
            "Mwiki & Kasarani Feeder Roads: Issue — Potholed, muddy estate roads cripple commuters and local businesses. Solution — Prioritize all-weather tarmac, safe pedestrian walkways, and organized matatu bays.",
            "Sports, Creative & Youth Enterprise: Issue — Thousands of local youth lack structured employment near Kasarani Stadium. Solution — Fund sports academies, fabrication labs, and event-supply SMEs for local youth.",
        ]),
    },
    'roysambu': {
        'description': (
            "Roysambu — covering Githurai, Kahawa West, Zimmerman, Roysambu, and Kahawa — is a dense university and "
            "commuter corridor along Thika Superhighway. High-density apartment growth has strained water and sewer "
            "lines, while residents face Githurai market congestion and deadly Thika/Kamiti Road pedestrian blackspots."
        ),
        'economic_focus': (
            "Harnessing the university and youth population to build a vibrant tech-startup, e-commerce, and modern "
            "retail corridor along Thika Superhighway and Kamiti Road."
        ),
        'key_priorities': "\n".join([
            "Drainage Clearing & Storm Water System: Issue — Blocked trenches and rapid apartment runoff flood Zimmerman, Roysambu, and Githurai streets. Solution — Desilt clogged channels and build an integrated storm water drainage network tied to estate roads.",
            "Githurai & Kahawa West Market Upgrade: Issue — Congested open-air trading spills onto highways, endangering traders and commuters. Solution — Build modern, multi-level markets with cold storage, clean sanitation, and secure lighting.",
            "Thika & Kamiti Road Pedestrian Safety: Issue — High-speed highway traffic causes frequent pedestrian fatalities. Solution — Construct accessible footbridges, lighted zebra crossings, and safe commuter pick-up bays.",
            "Graduate Startups & Water Reliability: Issue — Youth unemployment and erratic water supply hit student and family estates hard. Solution — Launch ward startup incubators with seed grants and upgrade estate water reticulation.",
        ]),
    },
    'ruaraka': {
        'description': (
            "Ruaraka — spanning Baba Dogo, Utalii, Mathare North, Lucky Summer, and Korogocho — combines industrial "
            "factories with dense informal settlements. Residents face industrial river pollution, frequent water "
            "pipeline breaks along Korogocho-Dandora lines, seasonal flooding, and classroom overcrowding."
        ),
        'economic_focus': (
            "Turning the Korogocho waste corridor into a clean, worker-owned circular economy while enforcing local "
            "youth hiring and clean manufacturing in Baba Dogo."
        ),
        'key_priorities': "\n".join([
            "Drainage Clearing & Storm Water System: Issue — Blocked drains and swollen riverbanks flood Mathare North, Lucky Summer, and Korogocho. Solution — Clear clogged channels, build lined storm water drains, and protect Nairobi River embankments.",
            "Industrial Pollution Control & Local Jobs: Issue — Untreated factory effluent pollutes local waterways while Ruaraka youth remain unemployed. Solution — Enforce NEMA effluent standards and incentivize Baba Dogo factories to hire and train local youth.",
            "Resilient Water Trunk Protection: Issue — Heavy rains wash away Korogocho-Dandora water lines, leaving wards dry. Solution — Reinforce river-crossing water pipelines and build ward storage tanks.",
            "Green Recycling Cooperatives & Schools: Issue — Informal waste workers face exploitation and public schools are overcrowded. Solution — Formalize worker-owned biogas/recycling saccos and build new ward classrooms.",
        ]),
    },
    'mathare': {
        'description': (
            "Mathare — covering Hospital, Mabatini, Huruma, Ngei, Mlango Kubwa, and Kiamaiko — faces some of "
            "Nairobi's most acute flash-flood risks along the Mathare River, alongside insecure land tenure, "
            "clean-water shortages, open drainage, and youth unemployment."
        ),
        'economic_focus': (
            "Formalizing Kiamaiko's livestock market, Huruma's retail corridors, and community-owned green "
            "construction and recycling enterprises with accessible micro-credit."
        ),
        'key_priorities': "\n".join([
            "Mathare River Flood Defense & Storm Drainage: Issue — Seasonal flash floods along Mathare River destroy homes and claim lives. Solution — Clear waste-choked channels, construct reinforced storm water drainage and gabions, and provide safe dignified relocation for high-risk riverbank homes.",
            "Clean Water & Modern Sanitation Blocks: Issue — Water scarcity and poor sanitation drive waterborne illnesses in Huruma and Mabatini. Solution — Expand metered public water kiosks and build clean, youth-managed sanitation facilities in every ward.",
            "Kiamaiko Market & Youth Talent Economy: Issue — High youth joblessness fuels crime despite strong artisan and sports talent. Solution — Modernize Kiamaiko livestock/meat trade and invest in sports, music, and vocational academies.",
            "Transparent NG-CDF & Tenure Security: Issue — Opaque bursaries and demolition fears undermine community trust. Solution — Publish all NG-CDF budgets online and champion participatory, non-displacement estate upgrading.",
        ]),
    },
    'makadara': {
        'description': (
            "Makadara — covering Viwandani (Industrial Area), Makongeni, Maringo/Hamza, and Harambee — is Nairobi's "
            "historic industrial and railway hub. Residents contend with factory air/water pollution, aging estate "
            "sewerage, clogged industrial storm drains, and Outer Ring Road traffic bottlenecks."
        ),
        'economic_focus': (
            "Revitalizing Industrial Area (Viwandani) as a clean, green-manufacturing and hemp-processing hub "
            "with fair wages, local youth quotas, and SME supplier contracts."
        ),
        'key_priorities': "\n".join([
            "Drainage Clearing & Storm Water System: Issue — Silted industrial and estate drains cause toxic flooding across Viwandani, Makongeni, and Hamza. Solution — Desilt trunk drains, separate industrial runoff from storm water, and upgrade estate drainage.",
            "Green Industrial Area Revitalization: Issue — Aging factories pollute nearby homes while shedding jobs. Solution — Offer county tax incentives for clean-energy manufacturing, hemp packaging, and local youth apprenticeships.",
            "Makongeni & Maringo Estate Renewal: Issue — Deteriorating sewerage and redevelopment uncertainty worry longtime residents. Solution — Rehabilitate estate sewer/water networks and guarantee transparent tenant-first housing upgrades.",
            "Outer Ring Safety & Technical Skills: Issue — Unsafe pedestrian crossings and skills mismatches hurt workers. Solution — Improve commuter walkways and upgrade local polytechnics for modern industrial trades.",
        ]),
    },
    'embakasi-central': {
        'description': (
            "Embakasi Central — spanning Kayole North, Kayole Central, Kayole South, Komarock, and Matopeni/Spring "
            "Valley — faces chronic water rationing whenever Eastlands trunk lines fail, alongside uncollected "
            "garbage, blocked estate storm drains, unlit streets, and overcrowded schools."
        ),
        'economic_focus': (
            "Empowering Kayole and Komarock's dense SME, transport, and retail economy with clean markets, "
            "electric boda boda financing, and youth artisan cooperatives."
        ),
        'key_priorities': "\n".join([
            "Drainage Clearing & Storm Water System: Issue — Blocked culverts and uncollected garbage turn Kayole and Matopeni streets into flood zones. Solution — Launch ward-level drain clearing teams and build lined storm water channels along all estate roads.",
            "End Eastlands Water Rationing: Issue — Outer Ring pipeline breaks cause severe dry spells and jerrycan price spikes. Solution — Connect estates to backup transmission lines, build ward storage reservoirs, and curb water cartels.",
            "Solar Street Lighting & Safe Roads: Issue — Dark alleys and potholed links fuel insecurity and hurt night businesses. Solution — Install solar streetlights across all wards and tarmac priority feeder roads.",
            "Public Schools & Youth Boda Boda Saccos: Issue — Overcrowded classrooms and high youth unemployment hold families back. Solution — Construct new public classrooms and fund low-interest electric boda boda and artisan saccos.",
        ]),
    },
    'embakasi-east': {
        'description': (
            "Embakasi East — covering Utawala, Mihango, Embakasi, and Upper/Lower Savanna — is Nairobi's fast-growing "
            "eastern gateway next to JKIA. Rapid estate expansion has outpaced storm water drainage, paved feeder "
            "roads, piped water, and public sewerage, causing severe flooding and Eastern Bypass gridlock."
        ),
        'economic_focus': (
            "Building an export-oriented aviation logistics, cold-chain, and hemp/horticulture processing hub "
            "around JKIA that prioritizes local youth and SMEs."
        ),
        'key_priorities': "\n".join([
            "Drainage Clearing & Storm Water System: Issue — Poor natural channeling and blocked drains cause severe flash floods across Utawala, Mihango, and Savanna. Solution — Construct engineered storm water drainage networks alongside upgraded Eastern Bypass feeder roads.",
            "Piped Water & Sewerage Rollout: Issue — Fast-growing estates rely heavily on unregulated boreholes and exhausters. Solution — Accelerate NCWSC piped water extensions and trunk sewer connections across Utawala and Mihango.",
            "JKIA Logistics & Youth Employment: Issue — Local graduates are sidelined from airport freight and warehousing jobs. Solution — Establish aviation/logistics TVET pipelines and SME export facilitation desks.",
            "24/7 Health Centers & SME Relief: Issue — Residents travel far for emergency care while small traders face multiple levies. Solution — Equip ward maternity/emergency clinics and consolidate county business permits.",
        ]),
    },
    'embakasi-north': {
        'description': (
            "Embakasi North — covering Kariobangi North and Dandora Areas I through IV — bears the brunt of the "
            "Dandora dumpsite crisis: toxic smoke, respiratory disease, and leachate contaminating waterways. "
            "Residents also suffer water pipeline washouts during rains and clogged estate drains."
        ),
        'economic_focus': (
            "Replacing open dumping in Dandora with a clean waste-to-energy and sorting facility while upgrading "
            "Kariobangi Light Industries into a high-value manufacturing cluster."
        ),
        'key_priorities': "\n".join([
            "Dandora Dumpsite Clean-Up & Waste-to-Energy: Issue — Toxic smoke and leachate from open dumping cause chronic respiratory illness and river pollution. Solution — Decommission open burning, build a modern waste-to-energy plant, and employ local residents safely.",
            "Drainage Clearing & Storm Water System: Issue — Silted channels and dumpsite runoff flood Dandora Phases I–IV and Kariobangi North. Solution — Unblock storm drains, build retention basins, and separate leachate from community waterways.",
            "Resilient Water Supply & Respiratory Care: Issue — Korogocho-Dandora pipeline breaks leave estates dry while pollution harms lungs. Solution — Reinforce trunk water pipes and provide free respiratory screening at upgraded ward clinics.",
            "Kariobangi Light Industries Modernization: Issue — Skilled metalworkers and artisans lack reliable power and capital. Solution — Supply stable three-phase power, shared machinery pools, and export market linkages.",
        ]),
    },
    'embakasi-south': {
        'description': (
            "Embakasi South — encompassing Pipeline, Tassia, Imara Daima, Kwa Njenga, Kwa Reuben, and Kware — faces "
            "Nairobi's sharpest high-density urban crisis. Uncontrolled tenement growth in Pipeline and Tassia has "
            "triggered NEMA-flagged environmental degradation, open overflowing sewers, potholed roads (e.g., "
            "Trans-Army Road / Plot 10), and utility/pipeline safety hazards."
        ),
        'economic_focus': (
            "Connecting Pipeline and Imara Daima's huge industrial workforce to formal green-manufacturing and "
            "logistics jobs while enforcing safe, dignified high-density estate infrastructure."
        ),
        'key_priorities': "\n".join([
            "Pipeline & Tassia Drainage, Sewer & Road Overhaul: Issue — Overflowing open sewers, solid waste heaps, and potholed roads (Trans-Army Rd, Plot 10) choke daily life. Solution — Clear and enclose storm water and sewer lines, tarmac feeder roads, and build safe pedestrian walkways.",
            "Building & Utility Pipeline Safety Enforcement: Issue — Uncontrolled tenements and reckless drilling (e.g., near Tassia's petroleum pipeline) risk catastrophic accidents. Solution — Enforce strict NEMA/structural inspections, clear utility wayleaves, and map underground lines.",
            "Reliable Piped Water & Public Schools: Issue — Extreme density overwhelms water taps and leaves children without nearby public schools. Solution — Expand high-capacity water lines and construct new public primary schools and ward hospitals.",
            "Mombasa Road Commuter Safety & SME Credit: Issue — Workers risk lives crossing busy corridors while local traders lack capital. Solution — Build safe pedestrian bridges, organized transit bays, and affordable youth/SME credit.",
        ]),
    },
    'embakasi-west': {
        'description': (
            "Embakasi West — covering Umoja I, Umoja II, Mowlem, and Kariobangi South — is a densely populated "
            "working-class hub. Residents regularly endure Outer Ring Road pipeline disruptions that trigger steep "
            "water-vendor price spikes, alongside blocked estate storm drains and deteriorating inner roads."
        ),
        'economic_focus': (
            "Modernizing Umoja and Mowlem commercial hubs, supporting Kariobangi South Jua Kali artisans, and "
            "expanding digital and green-tech jobs for youth."
        ),
        'key_priorities': "\n".join([
            "Drainage Clearing & Storm Water System: Issue — Clogged estate drains and broken culverts flood Umoja I & II, Mowlem, and Kariobangi South during heavy rains. Solution — Desilt drains proactively before rainy seasons and rebuild collapsed storm water channels.",
            "Water Security & Ending Vendor Price Spikes: Issue — Outer Ring Road trunk line damage cuts off Umoja, causing 20-litre jerrycan prices to surge. Solution — Link Umoja and Mowlem to alternative Athi Water transmission lines and install ward storage tanks.",
            "Umoja & Mowlem Market Modernization: Issue — Aging, congested markets lack proper sanitation and fire safety. Solution — Renovate trading centers with clean ablution blocks, drainage, and secure stalls.",
            "Youth Digital Hubs & Transparent NG-CDF: Issue — Youth underemployment and opaque project funding frustrate residents. Solution — Fund coding/solar apprenticeships and publish all constituency budgets publicly.",
        ]),
    },
}


# Regional archetypes keyed by normalized county name
COAST_COUNTIES = {'mombasa', 'kwale', 'kilifi', 'tana river', 'lamu', 'taita taveta'}
ASAL_NORTH_COUNTIES = {'garissa', 'wajir', 'mandera', 'marsabit', 'isiolo', 'turkana', 'samburu', 'west pokot', 'baringo'}
CENTRAL_HIGHLAND_COUNTIES = {'nyandarua', 'nyeri', 'kirinyaga', "murang'a", 'muranga', 'kiambu', 'meru', 'tharaka-nithi', 'tharaka nithi', 'embu'}
RIFT_AGRI_COUNTIES = {'nakuru', 'narok', 'kajiado', 'kericho', 'bomet', 'uasin gishu', 'trans nzoia', 'elgeyo-marakwet', 'elgeyo marakwet', 'nandi', 'laikipia'}
LAKE_WESTERN_COUNTIES = {'kisumu', 'siaya', 'homa bay', 'migori', 'kisii', 'nyamira', 'kakamega', 'vihiga', 'bungoma', 'busia'}
EASTERN_COUNTIES = {'machakos', 'makueni', 'kitui'}


def _clean_county_name(name):
    return re.sub(r'\s+county$', '', name.strip(), flags=re.IGNORECASE)


def _generate_regional_profile(constituency_name, county_name):
    short_county = _clean_county_name(county_name)
    key = short_county.lower()

    if key in COAST_COUNTIES:
        description = (
            f"{constituency_name} Constituency in {short_county} County is part of Kenya's vital coastal corridor, "
            f"rich in maritime heritage, eco-tourism potential, and tropical agriculture. The Roots Party agenda "
            f"for {constituency_name} focuses on unlocking the Blue Economy, resolving historical land injustices, "
            f"and building value-added coastal industries that put local families first."
        )
        economic_focus = (
            f"Expanding artisanal fisheries cold-chains, coastal eco-tourism, cashew and coconut agro-processing, "
            f"and regulated industrial hemp cultivation to create high-value export jobs across {constituency_name}."
        )
        priorities = [
            f"Blue Economy & Fisheries: Equip {constituency_name} fishing cooperatives with modern boats, ice plants, and direct export links.",
            f"Land Dignity & Title Deeds: Fast-track secure community and household land tenure across all wards.",
            f"Youth Tourism & Maritime Skills: Fund hospitality, boat-building, and marine-tech TVET scholarships.",
            f"Clean Water & Coastal Roads: Expand desalination/piped water access and all-weather market feeder roads.",
        ]
    elif key in ASAL_NORTH_COUNTIES:
        description = (
            f"{constituency_name} Constituency in {short_county} County holds vast untapped wealth in livestock, "
            f"solar and wind energy, gum arabic, and dryland niche markets. The Roots Party rejects decades of "
            f"marginalization and commits to turning {constituency_name} into a resilient, export-ready economic hub."
        )
        economic_focus = (
            f"Modernizing pastoral livestock value chains (abattoirs, leather, and meat exports), deploying "
            f"community solar mini-grids, and pioneering regulated dryland hemp and snake-venom biotech enterprises."
        )
        priorities = [
            f"Water Harvesting & Irrigation: Construct mega-sand dams, solar boreholes, and drought-resilient water pans in {constituency_name}.",
            f"Livestock Value Addition: Establish local disease-free zones, modern abattoirs, and fair-price pastoralist cooperatives.",
            f"Solar Energy & Digital Connectivity: Power schools, clinics, and trading centers with reliable off-grid solar.",
            f"Peace & Border Trade Corridors: Strengthen community policing and cross-border commerce infrastructure.",
        ]
    elif key in CENTRAL_HIGHLAND_COUNTIES:
        description = (
            f"{constituency_name} Constituency in {short_county} County sits in Kenya's fertile highland belt, "
            f"known for hardworking smallholder farmers and vibrant market towns. The Roots Party blueprint "
            f"liberates {constituency_name} farmers from cartels and low crop prices through agro-industrialization "
            f"and high-value industrial hemp diversification."
        )
        economic_focus = (
            f"Replacing cartel-controlled commodity marketing with farmer-owned processing hubs for coffee, tea, "
            f"dairy, macadamia, and licensed industrial hemp — multiplying per-acre farm incomes across {constituency_name}."
        )
        priorities = [
            f"Farmer-Owned Value Addition: Build local cold storage, dairy chillers, and agro-processing plants in {constituency_name}.",
            f"Hemp Diversification Pilots: Introduce high-return industrial hemp alongside traditional highland crops.",
            f"Feeder Roads & Market Access: Tarmac rural farm-to-market roads to eliminate post-harvest losses.",
            f"Youth Agribusiness & Tech: Provide zero-collateral startup credit and modern TVET skills for young farmers.",
        ]
    elif key in RIFT_AGRI_COUNTIES:
        description = (
            f"{constituency_name} Constituency in {short_county} County is a cornerstone of Kenya's agricultural, "
            f"livestock, and eco-tourism heartland. The Roots Party agenda transforms {constituency_name} from "
            f"raw-commodity production into a high-margin agro-processing, clean-energy, and sports-economy powerhouse."
        )
        economic_focus = (
            f"Establishing modern grain, dairy, and industrial-hemp processing parks in {constituency_name}, "
            f"lowering farm input costs, and opening direct regional and international export channels."
        )
        priorities = [
            f"Agro-Processing & Storage: Build modern silos, milk-cooling hubs, and farmer cooperatives across {constituency_name}.",
            f"Green Gold Diversification: Support licensed hemp and medicinal-plant cultivation to multiply farmer earnings.",
            f"Rural Infrastructure & Energy: Upgrade market roads, rural electrification, and clean irrigation schemes.",
            f"Youth Sports & Enterprise: Invest in local talent academies, vocational hubs, and affordable SME credit.",
        ]
    elif key in LAKE_WESTERN_COUNTIES:
        description = (
            f"{constituency_name} Constituency in {short_county} County is endowed with rich soils, abundant "
            f"freshwater resources, and an energetic youth population. The Roots Party commits to reviving local "
            f"agro-industries, modernizing markets, and turning {constituency_name} into a thriving Lake Basin trade hub."
        )
        economic_focus = (
            f"Revitalizing smallholder agriculture through industrial hemp, aquaculture, fruit and grain processing, "
            f"and cross-border SME trade across {constituency_name} and the wider East African market."
        )
        priorities = [
            f"Agro-Industry & Hemp Parks: Set up farmer-owned processing units to replace raw-crop exports in {constituency_name}.",
            f"Aquaculture & Water Security: Support modern fish-farming cooperatives and clean piped water projects.",
            f"Market & Boda Boda Hubs: Build shaded, solar-lit trading centers and affordable youth transport saccos.",
            f"Education & Healthcare: Equip public schools, technical colleges, and ward health centers transparently.",
        ]
    elif key in EASTERN_COUNTIES:
        description = (
            f"{constituency_name} Constituency in {short_county} County combines resilient dryland agriculture "
            f"with growing logistics and industrial corridors. The Roots Party plan focuses on water security, "
            f"drought-tolerant high-value crops, and youth manufacturing jobs across {constituency_name}."
        )
        economic_focus = (
            f"Unlocking drought-resilient industrial hemp, fruit processing (mango and citrus), sand-harvesting "
            f"regulation, and SME logistics hubs linked to major highways."
        )
        priorities = [
            f"Water Security First: Construct earth dams, community boreholes, and drip-irrigation networks in {constituency_name}.",
            f"Fruit & Hemp Value Chains: Build local juice/pulp processing and hemp-fiber cottage industries.",
            f"Youth Skills & Manufacturing: Establish modern TVET workshops and digital work centers in every ward.",
            f"Fair Natural Resource Governance: Ensure local communities benefit directly from sand and mineral wealth.",
        ]
    else:
        description = (
            f"{constituency_name} Constituency in {short_county} County is an integral part of the Roots Party "
            f"grassroots movement for economic liberation. Our local agenda puts land, labour, and human dignity "
            f"at the center of constituency development."
        )
        economic_focus = (
            f"Empowering local farmers, traders, and youth cooperatives in {constituency_name} through value-added "
            f"agriculture, regulated hemp industrialization, and transparent NG-CDF governance."
        )
        priorities = [
            f"Local Economic Diversification: Support farmer cooperatives and high-value agro-processing in {constituency_name}.",
            f"Youth Employment & TVET: Expand vocational training, digital hubs, and zero-collateral SME credit.",
            f"Clean Water & Roads: Prioritize all-weather feeder roads and reliable community water projects.",
            f"Accountable Leadership: Publish constituency development projects and bursaries openly for all residents.",
        ]

    return {
        'description': description,
        'economic_focus': economic_focus,
        'key_priorities': "\n".join(priorities),
    }


class Command(BaseCommand):
    help = 'Seed rich, county-tailored content (description, economic_focus, key_priorities) for all constituencies.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--overwrite',
            action='store_true',
            help='Overwrite existing constituency content instead of only filling blank fields.',
        )

    def handle(self, *args, **options):
        overwrite = options['overwrite']
        constituencies = Constituency.objects.select_related('county').all()
        updated = 0

        for const in constituencies:
            if not overwrite and const.description and const.economic_focus and const.key_priorities:
                continue

            profile = NAIROBI_PROFILES.get(const.slug) or _generate_regional_profile(
                const.name, const.county.name
            )

            changed = False
            if overwrite or not const.description:
                const.description = profile['description']
                changed = True
            if overwrite or not const.economic_focus:
                const.economic_focus = profile['economic_focus']
                changed = True
            if overwrite or not const.key_priorities:
                const.key_priorities = profile['key_priorities']
                changed = True

            if changed:
                const.save(update_fields=['description', 'economic_focus', 'key_priorities'])
                updated += 1

        self.stdout.write(
            self.style.SUCCESS(f'Successfully seeded content for {updated} constituencies (total: {constituencies.count()}).')
        )
