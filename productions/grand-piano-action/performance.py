"""The original four-note phrase and its shared action clock at 30 fps."""

FPS = 30
FRAMES = 234
CUT = 63
PEDAL_DOWN = (117, 123)
PEDAL_UP = (207, 213)
# MIDI pitch, strike frame, source recording, semitone adjustment, peak.
NOTES = (
    (60, 105, 'C4v6', 0, .25),
    (60, 113, 'C4v8', 0, .31),
    (64, 128, 'D#4v7', 1, .27),
    (67, 145, 'F#4v7', 1, .29),
)
KEYS = (60, 62, 64, 65, 67)
