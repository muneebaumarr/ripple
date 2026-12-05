from app.requests.models import BloodComponent

ABO = {"O": frozenset(), "A": frozenset("A"), "B": frozenset("B"), "AB": frozenset("AB")}


def potential_match(component: BloodComponent, donor: str, recipient: str) -> bool:
    """Conservative label filter for demo candidates. Staff must confirm suitability."""
    donor_abo, recipient_abo = ABO.get(donor[:-1]), ABO.get(recipient[:-1])
    if donor_abo is None or recipient_abo is None or donor[-1:] not in {"+", "-"} or recipient[-1:] not in {"+", "-"}:
        return False
    if component == BloodComponent.RED_CELLS:
        return donor_abo <= recipient_abo and (donor[-1] == "-" or recipient[-1] == "+")
    if component == BloodComponent.PLASMA:
        return recipient_abo <= donor_abo
    return component == BloodComponent.PLATELETS and donor == recipient
