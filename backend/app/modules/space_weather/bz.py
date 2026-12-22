"""Wording for Bz in AI prompts."""


def describe_bz(bz: float | None) -> str:
    """Bz with its direction spelled out: given only the number, the model has called a positive
    (northward) Bz southward."""
    if bz is None:
        return "unavailable"
    if bz < 0:
        return f"{bz} nT (southward, favours aurora)"
    if bz > 0:
        return f"{bz} nT (northward, suppresses aurora)"
    return f"{bz} nT (neutral)"
