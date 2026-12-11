"""Centimetre-space geometry for the original two-roller shopping bag."""
from dataclasses import dataclass
from math import acos, atan2, cos, hypot, pi, sin, sqrt

import numpy as np

LENGTH = 46.0
CORE = 1.475
PITCH = .170
EXIT = (2.91, 1.85)
EXIT_R = hypot(*EXIT)
EXIT_A = atan2(EXIT[1], EXIT[0])
K = PITCH/(2*pi)
ROWS, COLS = 184, 60
ROLLER_X = 2.28
ROLLER_Y = (1.46, 2.23)
ROLLER_R = .155
FREE_MAX = 42.05


def smooth(value):
    t = min(1.0, max(0.0, value))
    return t*t*(3-2*t)


def ramp(t, start, end):
    return smooth((t-start)/(end-start))


def mix(a, b, t):
    return a+(b-a)*t


def width_parameter(col):
    panel, local = divmod(col, COLS//6)
    near = {1: .005, COLS//6-1: .995}
    return (panel + (near.get(local, local/(COLS//6)) if 1 < col < COLS-1 else local/(COLS//6)))/6


WIDTH_SAMPLES = np.array([width_parameter(col) for col in range(COLS+1)])


@dataclass
class Web:
    free: float
    opened: float = 0
    jam: float = 0

    def __post_init__(self):
        available = LENGTH-self.free
        self.wound = max(0, available-3.4)
        for _ in range(5):
            self.radius = sqrt(CORE**2+2*K*self.wound)
            self.lead = sqrt(EXIT_R**2-self.radius**2)
            self.wound = max(0, available-self.lead)
        self.radius = sqrt(CORE**2+2*K*self.wound)
        self.tangent = EXIT_A+acos(self.radius/EXIT_R)
        self.phase = self.tangent+(self.radius-CORE)/K
        self.lead = sqrt(EXIT_R**2-self.radius**2)

    def point(self, s, u, side):
        return tuple(self.points(np.array(s), np.array(u), np.array(side)))

    def points(self, s, u, side):
        folded_y, folded_z = self.fold_section(u)
        flat_z = 33*(u-.5)
        free_s = np.maximum(0,s-self.wound-self.lead)

        def smooth_array(x, start, end):
            t=np.clip((x-start)/(end-start),0.,1.)
            return t*t*(3-2*t)

        spread = self.opened*smooth_array(free_s,.16,8.7)
        seam = smooth_array(np.minimum(u,1-u)*28,0.,1.)
        # Loosen the fold stack just outside the slot before opening it.
        # The separation has to precede the change in fold direction.
        slack = .28*smooth_array(free_s,.16,.95)*smooth(self.opened/.18)
        release = smooth_array(free_s,.02,.56)
        slack += .18*release
        lift = (7.6*spread+slack)*(1-spread)
        depth = (1-spread)*folded_y + lift*(u-.5)
        z = mix(folded_z,flat_z,spread)

        # Follow the sampled fold profile. A tangent based on the ideal
        # curve can turn sooner than the triangulated cloth at a fold.
        columns = np.searchsorted(WIDTH_SAMPLES, u)
        meter = np.clip(columns, 0, COLS)
        prev_u = WIDTH_SAMPLES[np.maximum(0, meter-1)]
        next_u = WIDTH_SAMPLES[np.minimum(COLS, meter+1)]
        ya, za = self.fold_section(prev_u)
        yb, zb = self.fold_section(next_u)
        dy1 = (1-spread)*(folded_y-ya) + lift*(u-prev_u)
        dz1 = (1-spread)*(folded_z-za) + 33*spread*(u-prev_u)
        dy2 = (1-spread)*(yb-folded_y) + lift*(next_u-u)
        dz2 = (1-spread)*(zb-folded_z) + 33*spread*(next_u-u)
        len1 = np.maximum(np.hypot(dy1,dz1),1e-8)
        len2 = np.maximum(np.hypot(dy2,dz2),1e-8)
        dy = dy1/len1 + dy2/len2
        dz = dz1/len1 + dz2/len2
        length = np.maximum(np.hypot(dy,dz),1e-8)
        flatten = smooth_array(spread,.58,.70)
        normal_y = mix(dz/length,1,flatten)
        normal_z = (1-flatten)*(-dy/length)
        mouth = smooth_array(spread,.70,1)
        opening_clearance = .020*smooth_array(spread,.003,.055)
        gap = (.008 + .002*release + opening_clearance + (2.42+.82*smooth_array(s,36,45))*mouth)*seam
        depth += side*gap*normal_y + .145*np.sin(.41*s+10*u)*np.sin(pi*u)*mouth
        z += side*gap*normal_z
        radius = np.sqrt(CORE**2+2*K*s)
        angle = self.phase-(radius-CORE)/K
        amount = (s-self.wound)/self.lead
        tangent_x,tangent_y=cos(self.tangent),sin(self.tangent)
        lead_x = mix(self.radius*tangent_x,EXIT[0],amount) + depth*tangent_x
        lead_y = mix(self.radius*tangent_y,EXIT[1],amount) + depth*tangent_y
        skew = self.jam*np.tanh(z/5)*smooth_array(free_s,0,6)
        drape = -.52*spread*spread*np.sin(pi*free_s/max(1,self.free))
        x=np.where(s<=self.wound,(radius+depth)*np.cos(angle),
                   np.where(s<self.wound+self.lead,lead_x,EXIT[0]+free_s+skew))
        y=np.where(s<=self.wound,(radius+depth)*np.sin(angle),
                   np.where(s<self.wound+self.lead,lead_y,EXIT[1]+depth+drape))
        return np.stack((x,y,z),axis=-1)


    @staticmethod
    def fold_section(u):
        panel = np.minimum(5, (6*u).astype(int))
        local = 6*u-panel
        pos = np.clip((local-.005)/.990,0,1)
        accordion = np.where(panel%2==0,pos,1-pos)-.5
        fold_radius = .013
        folded_z = 5.374*accordion
        folded_y = (panel-2.5)*2*fold_radius
        boundary = np.rint(6*u).astype(int)
        on_turn = (6*u-boundary)/.005
        turn = (boundary>=1)&(boundary<=5)&(np.abs(on_turn)<=1.000001)
        angle = pi/2*(1+on_turn)
        sign = np.where(boundary%2==1,1,-1)
        folded_y = np.where(turn,(boundary-3)*2*fold_radius-fold_radius*np.cos(angle),folded_y)
        folded_z = np.where(turn,sign*(2.687+fold_radius*np.sin(angle)),folded_z)
        return folded_y, folded_z


SHUT = Web(0).phase
FULL = Web(FREE_MAX).phase


def pose_values(i, t):
    if i == 0:
        return FREE_MAX*(1-ramp(t,1.75,5.95)),1-ramp(t,.10,1.65),0.,1.
    if i == 1:
        return FREE_MAX*ramp(t,.8,6.4),ramp(t,6.9,9.8),0.,1-ramp(t,6.45,6.88)
    if i == 2:
        return 33*(1-ramp(t,4.1,10.4)),0.,0.,1.
    if i == 3:
        return 34-6*ramp(t,2.4,5.1),.8,3.6*ramp(t,2.4,6),1.
    if i == 4:
        return FREE_MAX-13*ramp(t,10.8,14.5),1-ramp(t,1.6,10.4),0.,1.
    if i == 5:
        return 22*(1-ramp(t,6.7,12.8)),0.,0.,1.
    if i == 6:
        return FREE_MAX*ramp(t,.55,7.18),0.,0.,1-ramp(t,7.26,7.60)
    if i == 7:
        return FREE_MAX,1.,0.,0.
    if i == 8:
        return FREE_MAX*(1-ramp(t,7.27,15.70)),1-ramp(t,3.35,6.25),0.,ramp(t,6.35,7.20)
    return 13*(1-ramp(t,1.8,6.6)),0.,0.,1.
