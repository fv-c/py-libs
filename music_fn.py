"""
Funzioni musicali, legate alla classe Event

Author: Francesco Vitucci
Date: 2026
"""

from classes import Event
from typing import List, Optional, Tuple, FrozenSet

def build_events_chords(
    pitches: List[Optional[List[int]]],
    rhythms: List[float]
) -> List[Event]:
    """
    pitches[i]:
      - None se pausa
      - lista di int (anche lunghezza 1) se suono
    rhythms[i]:
      - <0 pausa
      - >0 suono
    """
    if len(pitches) != len(rhythms):
        raise ValueError("pitches e rhythms devono avere la stessa lunghezza")

    events: List[Event] = []
    for pset, r in zip(pitches, rhythms):
        dur = abs(r)
        if r < 0:
            events.append(Event(is_rest=True, dur=dur, pitches=None))
        else:
            if pset is None or len(pset) == 0:
                raise ValueError("Nota (r>0) deve avere almeno un pitch")
            # ordino e rendo immutabile
            chord = tuple(sorted(pset))
            events.append(Event(is_rest=False, dur=dur, pitches=chord))
    return events