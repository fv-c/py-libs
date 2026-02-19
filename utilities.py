from classes import Event

def pretty_event(e: Event) -> str:
    """
    Rappresentazione leggibile di un evento.
    """
    if e.is_rest:
        return f"REST dur={e.dur}"
    else:
        chord = ",".join(str(p) for p in e.pitches)
        return f"CHORD {{{chord}}} dur={e.dur}"


def pretty_alignment_line(
    i: int,
    j: int,
    ea: Event,
    eb: Event,
    local_cost: float
) -> str:
    """
    Una riga di allineamento leggibile.
    """
    return (
        f"A[{i}] {pretty_event(ea):25s}  <->  "
        f"B[{j}] {pretty_event(eb):25s}  |  "
        f"costo locale = {local_cost:.4f}"
    )