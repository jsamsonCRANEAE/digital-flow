"""Measure what Unreal really holds and compare it with twin.json. In the editor: Tools > Execute Python Script, choose this file, after twin_import.py.

Checks the box of every part to 0.05 mm, that no triangle was dropped, that every copy stands in its place, and the length of the whole van. The result goes to the Output Log and to
Saved/Twin/measure.txt, so it can be read without anyone having to trust a picture."""
import os
import unreal
import twin_import as T
import twin_math as M

LIMIT = .05                                                          # mm


def box(sm):
    b = sm.get_bounding_box()
    a, c = b.get_editor_property('min'), b.get_editor_property('max')
    return [a.x, a.y, a.z, c.x, c.y, c.z]


def shapes(twin, out):
    rows, pairs, tri, short = [], [], 0, []
    for file in twin['files']:
        got = T.meshes(file)
        for p in {q['mesh']: q for q in twin['parts'] if q['file'] == file}.values():
            sm = T.find(got, p['mesh'], file)
            if not sm:
                rows.append((p['id'], None))
                continue
            b = box(sm)
            pairs.append((p['box'], b))
            rows.append((p['id'], M.off(p['box'], b) * 10))
            n = sm.get_num_nanite_triangles()
            tri += n
            if n and n < .995 * p['tri']:
                short.append(f"{p['id']} {n} of {p['tri']}")
    if pairs:
        j = M.judge(pairs)
        out.append(f"Axes: {j['way']}. Scale: {j['size']}. Mean difference {j['mean'] * 10:.4f} mm.")
    text, good = M.report(rows, LIMIT)
    out += ['SHAPES', text, f'Triangles in Nanite: {tri:,}.' + (f" Fewer than exported: {', '.join(short[:20])}" if short else '')]
    return good and not short


def places(twin, name, out):
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(f'{T.ROOT}/Maps/{name}')
    here = {a.get_actor_label(): a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if 'Twin' in [str(t) for t in a.tags]}
    rows, all_ = [], []
    for row in twin['levels'][name]:
        p = twin['parts'][row['part']]
        for i, at in enumerate(row['at']):
            label = p['id'] if len(row['at']) == 1 else f"{p['id']}.{i + 1}"
            a = here.get(label)
            if not a:
                rows.append((label, None))
                continue
            o = a.get_actor_transform()
            got = []
            for k in range(8):
                v = o.transform_location(unreal.Vector(*[p['box'][3 * (k >> x & 1) + x] for x in range(3)]))
                got.append([v.x, v.y, v.z])
            want = M.corners(p['box'], at)
            rows.append((label, max(abs(g - w) for q, r in zip(got, want) for g, w in zip(q, r)) * 10))
            all_ += got
    text, good = M.report(rows, LIMIT)
    out += [name.upper(), text]
    if name == 'Van' and all_:
        r = M.reach(all_)
        out.append(f'Van in Unreal: {(r[3] - r[0]) * 10:.1f} mm long, {(r[5] - r[2]) * 10:.1f} mm high.')
        out += [f"Model against Toyota, {w['what']}: {w['model']:.1f} mm, published {w['book']} mm, off by {w['model'] - w['book']:+.1f} mm." for w in twin['vehicle']['whole']]
    return good


def main(extra=''):
    """extra: what the garage has to say; it stands in the report and does not count for the result"""
    twin, out = T.load(), []
    good = [shapes(twin, out), *(places(twin, name, out) for name in twin['levels'])]
    out += [extra] if extra else []
    out.append('RESULT: ' + ('everything arrived, in size and in place.' if all(good) else 'NOT in order yet, see above.'))
    text = '\n'.join(out)
    d = os.path.join(T.HOME, 'Saved', 'Twin')
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'measure.txt'), 'w', encoding='utf-8') as f:
        f.write(text + '\n')
    for line in text.split('\n'):
        (unreal.log if all(good) else unreal.log_warning)('Twin: ' + line)


if __name__ == '__main__':
    main()
