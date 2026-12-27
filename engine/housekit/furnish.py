"""Place furniture from furniture.json, anchored at the middle of each back edge.
The optional draw key selects a design in the project ITEMS registry independently of placement id.
FOOT gives the area people can't walk through.

An option with "kind": "material" swaps finishes on fixed geometry: each choice's "mats" renames materials on the
faces a builder marked with finish(m, group).  The faces stay where they are, so every choice shares one lighting.
"""
from contextlib import contextmanager
from contextvars import ContextVar


_groups = ContextVar('groups')

_selection = ContextVar('furniture_selection', default=None)
_ALL = object()


@contextmanager
def choices(groups, picks=None, all_choices=False):
    defaults = {k: g['default'] for k, g in groups.items()}
    token = _selection.set(_ALL if all_choices else defaults | (picks or {}))
    previous = _groups.set(groups)
    try:
        yield
    finally:
        _selection.reset(token)
        _groups.reset(previous)


@contextmanager
def option(F, group, choice):
    """Geometry a room builder draws for one choice of a furniture.json group. Yields whether to draw it.
    A missing pick means the group's default, so a fixture is never left out. Obstacles drawn inside become
    the choice's footprint, like a placed piece of furniture."""
    picks = _selection.get()
    g = _groups.get().get(group)
    if not g:
        yield False
        return
    if choice not in {c['id'] for c in g['choices']}:
        raise ValueError(f'Unknown choice {choice} in {group}')
    on = picks is _ALL or picks[group] == choice
    nf, nm, no = len(F.m.faces), len(F.m.meshes), len(F.obst)
    yield on
    if not on: return
    tag = f'{group}:{choice}'
    for a in F.m.faces[nf:] + F.m.meshes[nm:]: a['opt'] = tag
    if not hasattr(F, 'optFoot'): F.optFoot = {}
    polygons = F.optFoot.setdefault(tag, [])
    for p in F.obst[no:]:
        polygons.append([[round(x, 4), round(y, 4)] for x, y in list(p.exterior.coords)[:-1]])
    if picks is _ALL: del F.obst[no:]


@contextmanager
def finish(m, group):
    """Mark what is drawn inside as taking the finish picked in this material option group."""
    nf, nm = len(m.faces), len(m.meshes)
    yield
    for a in m.faces[nf:] + m.meshes[nm:]: a['finish'] = group


def _finishes(F, data, picks):
    """Give every marked face the material of the shown choice (the default one when all are drawn, for the bake)
    and, when a choice would change it, the material under each choice in a['swap']."""
    by_group = {g['id']: {c['id']: c.get('mats', {}) for c in g['choices']}
                for g in data.get('options', []) if g.get('kind') == 'material' and g['id'] in F.options}
    for a in [*F.m.faces, *F.m.meshes]:
        group = a.get('finish')
        if group not in by_group: continue
        under = {c: mats.get(a['mat'], a['mat']) for c, mats in by_group[group].items()}
        if set(under.values()) == {a['mat']}: continue
        if picks is _ALL: a['swap'] = (group, under)
        a['mat'] = under[F.options[group]['default'] if picks is _ALL else picks.get(group, F.options[group]['default'])]

def furnish(F, floor, state, items, data):
    F.options = {k: dict(label=g['label'], default=g['default'],
                         choices=[dict(id=c['id'], label=c['label']) for c in g['choices']])
                 for k, g in _groups.get().items()}
    F.optFoot = getattr(F, 'optFoot', {})
    for e in data.get(floor, []):
        if not e.get('states', {}).get(state, True):
            continue
        fn, kw, foot = items[e.get('draw', e['id'])]
        def place():
            F.put(fn, e['x'], e['y'], e['rot'], z=e.get('z', 0), foot=foot, **kw)
        if opt := e.get('option'):
            with option(F, opt['group'], opt['choice']) as draw:
                if draw:
                    place()
        else:
            place()
    _finishes(F, data, _selection.get())
