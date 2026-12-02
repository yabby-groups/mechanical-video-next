"""Shot direction and shared motion tracks for the DT Swiss 350 experiment."""
import argparse
from pathlib import Path
from music import save


def beat(index, offset=0):
    return {'beat': index, 'offset': offset}


def seconds(time):
    return {'time': time}


shots = []
tracks = {}
events = []


def shot(at, name, reason, view, target, end_target, direction, end_direction, width, end_width):
    shots.append(dict(at=at, name=name, reason=reason, view=view, target=target,
                      end_target=end_target, direction=direction, end_direction=end_direction,
                      width=width, end_width=end_width))


def track(name, pairs):
    tracks[name] = [[mark, value] for mark, value in pairs]


def event(kind, name, start, at, end, reason):
    events.append(dict(type=kind+' Event', object=name, start=start, at=at, end=end, reason=reason))


shot(seconds(0), '01 Rear wheel', 'The opening hit finds a spinning wheel and rear cassette.',
     'wheel', (-1.65,0,.15), (-.95,0,.2), (1.0,-1,.34), (.85,-1,.34), 15.8, 12.9)
shot(beat(4), '02 Cassette', 'The first strong bar accent moves from the bicycle wheel to its hub.',
     'wheel', (.75,0,.19), (1.43,0,.04), (.74,-1,.34), (.49,-1,.28), 8.1, 6.5)
shot(beat(9), '03 Sprockets off', 'Angle change exposes the outboard extraction path on the off-center beat.',
     'closed', (.6,0,.04), (3.6,0,.09), (.10,-1,.43), (.31,-1,.53), 9.2, 10.0)
shot(beat(16), '04 Freehub body off', 'A downbeat hands attention from cassette to exposed body splines.',
     'closed', (1.53,0,0), (4.25,0,0), (.10,-1,.26), (.38,-1,.27), 7.1, 8.0)
shot(beat(24), '05 Two faces', 'The axial gap becomes a readable pair of opposing rings.',
     'closed', (2.55,0,.10), (2.97,0,.08), (.50,-1,.50), (.68,-1,.48), 8.5, 6.6)
shot(beat(32), '06 End-face machining', 'At the energy dip the camera can stay on the machined teeth.',
     'closed', (2.04,0,.12), (2.12,0,.14), (1.8,-.68,.43), (1.45,-.56,.49), 2.75, 2.55)
shot(beat(36), '07 Conical spring', 'The returning bass identifies the spring behind the face ring.',
     'closed', (.99,0,.12), (1.15,0,.17), (.19,-1,.45), (.45,-1,.52), 2.9, 2.8)
shot(beat(42), '08 Guide splines', 'Direction reverses around the axis to reveal the outer guide splines.',
     'closed', (3.93,0,.22), (3.82,0,.15), (-1.2,-1,.36), (-.83,-1,.45), 4.15, 3.55)
shot(beat(48), '09 Axial stack', 'The repeated phrase returns to both carriers and the aligned stack.',
     'closed', (2.8,0,.10), (2.3,0,.13), (.11,-1,.61), (.24,-1,.51), 11.9, 10.9)
shot(beat(54), '10 Hub side seating', 'Follow the left spring and ring as they return in assembly order.',
     'section', (.99,0,.24), (.27,0,.13), (.35,-1,.46), (.45,-1,.54), 5.1, 4.75)
shot(beat(62), '11 Freehub side seating', 'Cut across the axis to the spring and ring carried by the freehub.',
     'section', (4.65,0,.12), (4.56,0,.19), (-.52,-1,.40), (-.42,-1,.55), 5.5, 4.8)
shot(beat(67), '12 Carrier slides on', 'One continuous move follows the freehub home along the axle.',
     'section', (2.6,0,.07), (.23,0,.05), (.27,-1,.55), (.22,-1,.38), 11.1, 6.3)
shot(beat(72), '13 Drive and overrun', 'At the main drop the section keeps both rotating carriers in frame.',
     'section', (.23,0,.14), (.14,0,.14), (.47,-1,.42), (.22,-1,.40), 6.5, 5.6)
shot(beat(76), '14 Tooth ramp', 'The low hit cuts to the near-side ramp while the wheel overruns.',
     'macro', (.0,-.70,.46), (.04,-.72,.47), (.31,-1,.47), (.18,-1,.47), 2.55, 2.2)
shot(beat(80), '15 Spring axial travel', 'The next bar picks up the retreating ring and its spring.',
     'open', (.35,-.24,.25), (.41,-.2,.18), (.49,-1,.42), (.35,-1,.37), 3.90, 3.25)
shot(beat(84), '16 Return to drive', 'A shallow approach makes the ring close the remaining axial gap.',
     'macro', (.10,-.56,.49), (.10,-.61,.45), (.11,-1,.61), (.24,-1,.51), 2.48, 2.14)
shot(beat(88), '17 Locked in drive', 'Pull back on the bass to see both carriers turn at the same rate.',
     'section', (.10,0,.18), (.23,0,.12), (.68,-1,.37), (.49,-1,.39), 5.6, 6.3)
shot(beat(92), '18 Overrun from above', 'An oblique view contrasts the second release with coupled drive.',
     'section', (.21,0,.24), (.16,0,.21), (.35,-.80,1), (.53,-.84,.88), 5.0, 4.65)
shot(beat(96), '19 Last catch', 'The chorus splice coincides with the next view of the closing tooth faces.',
     'macro', (.10,-.64,.45), (.08,-.63,.44), (-.20,-1,.49), (.09,-1,.55), 2.42, 2.2)
shot(beat(100), '20 Full housing', 'Restore the full housing silhouette and follow the cassette toward the splines.',
     'closed', (3.23,0,.13), (2.42,0,.14), (.76,-1,.46), (.47,-1,.39), 11, 8.5)
shot(beat(107), '21 Cassette slides home', 'A tighter axial view makes the cassette seating visible.',
     'closed', (2.89,0,.19), (1.24,0,.12), (.44,-1,.52), (.34,-1,.48), 8.1, 6.15)
shot(beat(112), '22 Rear wheel running', 'Cut back to the wheel on the first beat after the cassette seats.',
     'wheel', (.31,0,.29), (-1.18,0,.19), (.6,-1,.48), (.87,-1,.33), 8.3, 15.0)
shot(beat(120), '23 Product finish', 'The last full phrase gives the spinning wheel a final view before the tail.',
     'wheel', (-1.16,0,.18), (-1.10,0,.18), (1.02,-1,.31), (.91,-1,.33), 14.6, 14.3)

track('cassette', [(seconds(0),0),(beat(10),0),(beat(18),10.6),
                   (beat(100),10.6),(beat(110),0)])
track('body', [(seconds(0),0),(beat(18),0),(beat(26),6.1),
               (beat(68),6.1),(beat(72),0)])
track('left_ring', [(seconds(0),0),(beat(26),0),(beat(31),2.04),
                    (beat(57),2.04),(beat(62),0)])
track('left_spring', [(seconds(0),0),(beat(30),0),(beat(36),1.31),
                      (beat(55),1.31),(beat(58),0)])
track('right_ring', [(seconds(0),0),(beat(28),0),(beat(34),-2.36),
                     (beat(65),-2.36),(beat(68),0)])
track('right_spring', [(seconds(0),0),(beat(32),0),(beat(38),-1.76),
                       (beat(62),-1.76),(beat(65),0)])
# Total angular travel of the wheel in turns, and accumulated carrier phase in teeth.
track('wheel_angle', [(seconds(0),0),(beat(10),-.84),(beat(72),-.84),
                      (beat(84),-1.67),(beat(97),-3.20),(beat(100),-3.35),
                      (beat(110),-3.35),(beat(126),-5.70),(seconds(61.63),-5.70)])
track('phase', [(seconds(0),0),(beat(72),0),(beat(83),4.77),(beat(87),4.0),
                (beat(91),4),(beat(94),5.86),(beat(97),5),
                (beat(119),5),(beat(126),6.82),(seconds(61.63),7)])
track('rim', [(seconds(0),210),(beat(0),730),(beat(2),345),
              (beat(70),345),(beat(72),1350),(beat(74),610),
              (beat(85),550),(beat(87),1020),(beat(89),520),
              (beat(112),520),(beat(120),800),(beat(126),390)])

event('Lighting','Wheel rim', seconds(0),beat(0),beat(2),'First isolated impact motivates a traveling highlight.')
event('Camera','Rear wheel and hub',seconds(0),beat(4),beat(4),'The camera arrives on the first recurring low-frequency bar accent.')
event('Assembly','Cassette',beat(10),beat(18),beat(18),'The cassette clears the outboard splines before the freehub body starts out.')
event('Reveal','Freehub body and two face rings',beat(18),beat(26),beat(26),'The axial gap opens across the instrumental phrase.')
event('Assembly','Hub-side ring',beat(26),beat(31),beat(31),'Finish pulling the ring before exposing its spring.')
event('Assembly','Freehub-side ring',beat(28),beat(34),beat(34),'A separate accent divides movement on the opposite side.')
event('Detail','End-face tooth ramps',beat(32),beat(32),beat(36),'The energy dip gives the new close view room.')
event('Assembly','Hub-side conical spring',beat(30),beat(36),beat(36),'The spring reaches its inspection position on the seam bar.')
event('Assembly','Freehub-side conical spring',beat(32),beat(38),beat(38),'The spring follows the ring along the same axis.')
event('Reveal','Cutaway housing',beat(54),beat(54),beat(54),'The section exposes the seats before components return.')
event('Assembly','Hub spring then ring',beat(55),beat(58),beat(62),'Show the spring seated before the ring finishes going in.')
event('Assembly','Freehub spring then ring',beat(62),beat(65),beat(68),'Use the phrase rise for the corresponding pair on the other side.')
event('Assembly','Freehub body',beat(68),beat(72),beat(72),'The two housings meet at the first chorus attack.')
event('Lighting','Ratchet edge light',beat(70),beat(72),beat(74),'Edge highlights grow with the low-frequency surge.')
event('Mechanical','Wheel overrun',beat(72),beat(76),beat(83),'The wheel advances ahead of the carrier while the ramp moves the ring axially.')
event('Impact','Drive faces catch',beat(83),beat(87),beat(88),'The driver catches up at the next scheduled bass pulse.')
event('Mechanical','Locked drive',beat(87),beat(88),beat(91),'Both carriers stay in a common angular phase for the wider shot.')
event('Impact','Second catch',beat(94),beat(97),beat(99),'Close the phase gap just after the repeated phrase entrance.')
event('Assembly','Cassette slides home',beat(100),beat(110),beat(110),'The cassette seats before cutting back to the wheel.')
event('Mechanical','Final wheel settles',beat(112),beat(126),seconds(61.63),'The last strong pulse lands on the final turn into the original decaying tail.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path)
    labels = [dict(text='DT Swiss 350 / 36 SL', start=beat(0), end=beat(7))]
    save(parser.parse_args().path, dict(shots=shots, tracks=tracks, events=events, labels=labels))
