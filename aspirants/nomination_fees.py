"""2027 aspirant nomination fee schedule in Kenyan shillings."""

ELECTED_POSITIONS = (
    ("president", "President", 500_000),
    ("governor", "Governor", 250_000),
    ("senator", "Senator", 250_000),
    ("woman_rep", "County Woman Representative", 125_000),
    ("mp", "Member of National Assembly", 125_000),
    ("mca", "Member of County Assembly", 25_000),
)

PARTY_LIST_POSITIONS = (
    ("party_list_senate", "Senate party list", 10_000),
    ("party_list_national_assembly", "National Assembly party list", 10_000),
    ("party_list_county_assembly", "County Assembly party list", 5_000),
)

POSITIONS = ELECTED_POSITIONS + PARTY_LIST_POSITIONS
NOMINATION_FEES = {key: f"KES {amount:,}" for key, _, amount in POSITIONS}
