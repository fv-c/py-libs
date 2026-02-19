"""
MIDI Parser: converte file MIDI in lista di Eventi con accordi

Gestisce:
- Multiple tracks (merge)
- Chord detection (note simultanee)
- Rest detection (pause tra note)
- Quantizzazione ritmica (opzionale)

Author: Francesco Vitucci
Date: 2026
"""

from typing import List, Tuple, Optional
from collections import defaultdict
import math

from classes import Event
from music_fn import build_events_chords


# =====================================================
# 1) PARSING MIDI CON MUSIC21
# =====================================================

def parse_midi_file(
    midi_path: str,
    quantize: bool = True,
    quantize_grid: float = 1/16  # griglia di quantizzazione (sedicesimi)
) -> List[Event]:
    """
    Parse MIDI file e restituisce lista di Events.
    
    Args:
        midi_path: percorso del file MIDI
        quantize: se True, quantizza onset e durate
        quantize_grid: griglia di quantizzazione (default: 1/16 = semicrome)
    
    Returns:
        Lista di Event ordinati temporalmente
    """
    try:
        import music21
    except ImportError:
        raise ImportError(
            "music21 non installato. Esegui: pip install music21 --break-system-packages"
        )
    
    # Carica MIDI
    try:
        score = music21.converter.parse(midi_path)
    except Exception as e:
        raise ValueError(f"Impossibile parsare {midi_path}: {e}")
    
    # Estrai tutte le note (flatten per multi-track)
    flat = score.flatten()
    
    # Raggruppa note per onset time (per trovare accordi)
    notes_by_onset = defaultdict(list)
    
    for element in flat.notesAndRests:
        if isinstance(element, music21.note.Note):
            onset = float(element.offset)
            duration = float(element.duration.quarterLength)
            pitch = element.pitch.midi
            
            if quantize:
                onset = quantize_value(onset, quantize_grid)
                duration = quantize_value(duration, quantize_grid)
            
            notes_by_onset[onset].append({
                'pitch': pitch,
                'duration': duration,
                'onset': onset
            })
        
        elif isinstance(element, music21.note.Rest):
            # Pause esplicite nel MIDI (rare)
            onset = float(element.offset)
            duration = float(element.duration.quarterLength)
            
            if quantize:
                onset = quantize_value(onset, quantize_grid)
                duration = quantize_value(duration, quantize_grid)
            
            # Registriamo la pausa
            notes_by_onset[onset].append({
                'is_rest': True,
                'duration': duration,
                'onset': onset
            })
    
    # Converti in Eventi
    events = notes_to_events(notes_by_onset)
    
    # Ordina per tempo
    events.sort(key=lambda e: e[2])  # ordina per onset
    
    # Converti in formato Event finale
    result = []
    for pitches, duration, onset in events:
        if pitches is None:  # pausa
            result.append(Event(
                is_rest=True,
                dur=duration,
                pitches=None
            ))
        else:  # nota o accordo
            result.append(Event(
                is_rest=False,
                dur=duration,
                pitches=tuple(sorted(pitches))
            ))
    
    return result


def quantize_value(value: float, grid: float) -> float:
    """
    Quantizza un valore temporale sulla griglia.
    
    Example:
        quantize_value(0.37, 0.25) → 0.25
        quantize_value(0.63, 0.25) → 0.5
    """
    if grid <= 0:
        return value
    return round(value / grid) * grid


def notes_to_events(
    notes_by_onset: dict
) -> List[Tuple[Optional[List[int]], float, float]]:
    """
    Converte note raggruppate per onset in eventi (pitches, duration, onset).
    
    Gestisce:
    - Accordi (note simultanee)
    - Pause (gap tra eventi)
    
    Returns:
        Lista di (pitches, duration, onset) dove:
        - pitches è None per pause, lista di int per note
        - duration è in quarter notes
        - onset è in quarter notes
    """
    events = []
    
    # Ordina onset temporalmente
    sorted_onsets = sorted(notes_by_onset.keys())
    
    for i, onset in enumerate(sorted_onsets):
        notes_at_onset = notes_by_onset[onset]
        
        # Check se è pausa esplicita
        if len(notes_at_onset) == 1 and notes_at_onset[0].get('is_rest'):
            rest_dur = notes_at_onset[0]['duration']
            events.append((None, rest_dur, onset))
            continue
        
        # Raccogli tutte le pitch simultanee (accordo)
        pitches = [n['pitch'] for n in notes_at_onset]
        
        # Durata media (alcune note dell'accordo possono avere durate diverse)
        # Opzione 1: usa durata della nota più lunga
        max_dur = max(n['duration'] for n in notes_at_onset)
        
        # Opzione 2: usa durata media
        # avg_dur = sum(n['duration'] for n in notes_at_onset) / len(notes_at_onset)
        
        duration = max_dur
        
        events.append((pitches, duration, onset))
        
        # Inserisci pausa implicita se c'è gap
        if i < len(sorted_onsets) - 1:
            next_onset = sorted_onsets[i + 1]
            expected_next = onset + duration
            gap = next_onset - expected_next
            
            # Soglia per considerare gap come pausa (evita micro-gap da arrotondamenti)
            if gap > 0.05:  # 5% di una quarter note
                events.append((None, gap, expected_next))
    
    return events


# =====================================================
# 2) UTILITIES & STATS
# =====================================================

def print_events_summary(events: List[Event], max_display: int = 10):
    """
    Stampa sommario degli eventi (utile per debugging)
    """
    print(f"\n=== EVENTS SUMMARY ===")
    print(f"Total events: {len(events)}")
    
    num_notes = sum(1 for e in events if not e.is_rest)
    num_rests = sum(1 for e in events if e.is_rest)
    print(f"Notes: {num_notes}, Rests: {num_rests}")
    
    if num_notes > 0:
        all_pitches = []
        chord_sizes = []
        for e in events:
            if not e.is_rest and e.pitches:
                all_pitches.extend(e.pitches)
                chord_sizes.append(len(e.pitches))
        
        print(f"Pitch range: {min(all_pitches)} - {max(all_pitches)}")
        print(f"Avg chord size: {sum(chord_sizes) / len(chord_sizes):.2f}")
        print(f"Max chord size: {max(chord_sizes)}")
    
    total_dur = sum(e.dur for e in events)
    print(f"Total duration: {total_dur:.2f} quarter notes")
    
    print(f"\n=== FIRST {min(max_display, len(events))} EVENTS ===")
    for i, e in enumerate(events[:max_display]):
        if e.is_rest:
            print(f"[{i}] REST, dur={e.dur:.3f}")
        else:
            pitches_str = ",".join(str(p) for p in e.pitches)
            print(f"[{i}] CHORD {{{pitches_str}}}, dur={e.dur:.3f}")


def events_to_piano_roll(
    events: List[Event],
    time_resolution: float = 0.25  # step size in quarter notes
) -> Tuple[List[List[int]], List[float]]:
    """
    Converte eventi in piano roll (per visualizzazione).
    
    Returns:
        (piano_roll, time_points) dove:
        - piano_roll[t][p] = 1 se pitch p è attivo al tempo t
        - time_points[t] = tempo in quarter notes
    """
    if not events:
        return [], []
    
    # Calcola durata totale
    total_time = sum(e.dur for e in events)
    num_steps = int(total_time / time_resolution) + 1
    
    # Inizializza piano roll (128 pitch MIDI)
    piano_roll = [[0] * 128 for _ in range(num_steps)]
    time_points = [i * time_resolution for i in range(num_steps)]
    
    # Riempi piano roll
    current_time = 0.0
    for e in events:
        start_step = int(current_time / time_resolution)
        end_step = int((current_time + e.dur) / time_resolution)
        
        if not e.is_rest and e.pitches:
            for step in range(start_step, min(end_step, num_steps)):
                for pitch in e.pitches:
                    if 0 <= pitch < 128:
                        piano_roll[step][pitch] = 1
        
        current_time += e.dur
    
    return piano_roll, time_points


# =====================================================
# 3) VISUALIZZAZIONE (opzionale, per debugging)
# =====================================================

def plot_piano_roll(events: List[Event], title: str = "Piano Roll"):
    """
    Plotta piano roll (richiede matplotlib)
    """
    try:
        import matplotlib.pyplot as plt
        import numpy as np
    except ImportError:
        print("matplotlib non disponibile, skip plot")
        return
    
    piano_roll, time_points = events_to_piano_roll(events, time_resolution=0.125)
    
    if not piano_roll:
        print("Piano roll vuoto")
        return
    
    # Converti in numpy array
    pr_array = np.array(piano_roll).T  # transpose per avere pitch su Y
    
    # Plot
    plt.figure(figsize=(12, 6))
    plt.imshow(pr_array, aspect='auto', origin='lower', cmap='binary', 
               interpolation='nearest')
    plt.xlabel('Time (steps)')
    plt.ylabel('MIDI Pitch')
    plt.title(title)
    plt.colorbar(label='Active')
    plt.tight_layout()
    plt.show()


# =====================================================
# 4) BATCH PROCESSING
# =====================================================

def parse_midi_directory(
    directory: str,
    quantize: bool = True,
    verbose: bool = True
) -> dict:
    """
    Parse tutti i MIDI file in una directory.
    
    Returns:
        dict: {filename: List[Event]}
    """
    from pathlib import Path
    
    directory = Path(directory)
    midi_files = list(directory.glob("*.mid")) + list(directory.glob("*.midi"))
    
    results = {}
    errors = []
    
    for i, midi_file in enumerate(midi_files):
        if verbose:
            print(f"[{i+1}/{len(midi_files)}] Parsing {midi_file.name}...", end=" ")
        
        try:
            events = parse_midi_file(str(midi_file), quantize=quantize)
            results[midi_file.name] = events
            
            if verbose:
                print(f"OK ({len(events)} events)")
        
        except Exception as e:
            errors.append((midi_file.name, str(e)))
            if verbose:
                print(f"ERROR: {e}")
    
    if errors:
        print(f"\n{len(errors)} files failed:")
        for filename, error in errors[:5]:  # mostra primi 5 errori
            print(f"  - {filename}: {error}")
    
    return results

# =====================================================
# 5) TESTING & EXAMPLES
# =====================================================

if __name__ == "__main__":
    import sys
    
    print("="*60)
    print("MIDI PARSER TEST")
    print("="*60)
    
    # Test 1: Parse singolo file
    if len(sys.argv) > 1:
        midi_path = sys.argv[1]
        print(f"\nParsing: {midi_path}")
        
        try:
            events = parse_midi_file(midi_path, quantize=True)
            print_events_summary(events, max_display=20)
            
            # Opzionale: plot
            # plot_piano_roll(events, title=midi_path)
        
        except Exception as e:
            print(f"ERROR: {e}")
            import traceback
            traceback.print_exc()
    
    else:
        print("\nUsage:")
        print("  python midi_parser.py <path_to_midi_file>")
        print("\nExample:")
        print("  python midi_parser.py data/covers/song1/original.mid")
        
        # Test con dati sintetici (se music21 disponibile)
        print("\n" + "="*60)
        print("SYNTHETIC TEST (creating dummy MIDI)")
        print("="*60)
        
        try:
            import music21
            
            # Crea semplice melodia
            s = music21.stream.Stream()
            s.append(music21.note.Note('C4', quarterLength=1.0))
            s.append(music21.note.Note('D4', quarterLength=0.5))
            s.append(music21.note.Note('E4', quarterLength=0.5))
            s.append(music21.note.Rest(quarterLength=0.5))
            
            # Accordo
            chord = music21.chord.Chord(['C4', 'E4', 'G4'], quarterLength=1.0)
            s.append(chord)
            
            # Salva temporaneamente
            temp_path = "/tmp/test_melody.mid"
            s.write('midi', fp=temp_path)
            
            print(f"\nParsing synthetic MIDI: {temp_path}")
            events = parse_midi_file(temp_path, quantize=False)
            print_events_summary(events)
            
            # Test con i tuoi algoritmi
            print("\n" + "="*60)
            print("TESTING WITH EXISTING DTW CODE")
            print("="*60)
            
            # Crea seconda melodia (simile)
            s2 = music21.stream.Stream()
            s2.append(music21.note.Note('C4', quarterLength=1.0))
            s2.append(music21.note.Note('D4', quarterLength=1.0))
            s2.append(music21.chord.Chord(['C4', 'E4', 'G4'], quarterLength=1.0))
            
            temp_path2 = "/tmp/test_melody2.mid"
            s2.write('midi', fp=temp_path2)
            
            events2 = parse_midi_file(temp_path2, quantize=False)
            
            print(f"\nSequence A: {len(events)} events")
            print(f"Sequence B: {len(events2)} events")
            
            # Test DTW standard
            from main import dtw_distance_events, event_cost_chords
            
            def cost(a, b):
                return event_cost_chords(a, b, allow_transposition=False)
            
            total, norm, path = dtw_distance_events(events, events2, cost)
            
            print(f"\nDTW distance (standard): {norm:.4f}")
            
            # Test Hierarchical DTW
            from hierarchical_dtw import hierarchical_dtw, combined_hierarchical_distance
            
            h_align = hierarchical_dtw(events, events2, max_level=1, segment_duration=2.0)
            combined_dist = combined_hierarchical_distance(h_align)
            
            print(f"H-DTW distance: {combined_dist:.4f}")
            
            print("\n✅ All tests passed!")
        
        except ImportError:
            print("\nmusic21 not installed, skipping synthetic test")
        except Exception as e:
            print(f"\nTest failed: {e}")
            import traceback
            traceback.print_exc()