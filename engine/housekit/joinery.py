"""Minimal trim in the wall's local frame."""

def skirting(m, a, b, mat):
    m.box(a, -.014, .001, b, 0, .09, mat, skip='bd')


def casing(m, a, b, sill, head, kind, cut, height, settings):
    for x in (a-.055, b):
        m.box(x, -.02, sill, x+.055, 0, head, 'base', skip='b')
    m.box(a-.055, -.02, head, b+.055, 0, head+.055, 'base', skip='b')
    if sill:
        m.box(a-.07, -.055, sill-.035, b+.07, 0, sill, 'base', skip='b')


def window(m, w, sill, head, depth, mull=1, **kwargs):
    y = depth*.46
    for x in [0, w-.045] + [w*i/(mull+1)-.0225 for i in range(1, mull+1)]:
        m.box(x, y-.033, sill, x+.045, y+.033, head, 'frame')
    for z in (sill, head-.045):
        m.box(.045, y-.032, z, w-.045, y+.032, z+.045, 'frame')
    m.box(.04, y, sill+.04, w-.04, y+.006, head-.04, 'glass', 'glass')


def door(m, w, h, style, knob=None):
    m.box(.004, -.018, .012, w-.005, .018, h, 'door')
    for sign in (-1, 1):
        m.cyl((w-.085, sign*.018, .98), .022, .052, knob or 'metal',
              axis='y' if sign > 0 else '-y', seg=12)
        m.box(w-.19, sign*.063-.008, .97, w-.07, sign*.063+.008, .99, knob or 'metal')
