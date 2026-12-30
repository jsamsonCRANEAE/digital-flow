// How things work: one entry for each mechanism of the van, moved by hand on the bench (build.js) through a rig (rig.js).
//
//   for        ids of the parts that lead here. "tire" stands for all four, "strut_f" for both sides
//   name, about, role {part: what it does here}, note (what is estimated)
//   solid, split, glass, ghost   parts on show: whole, cut into their pieces, see-through, only outlined. Lists, or functions of the state s
//   pieces     assemblies of the engine bench it is made of; its places are then bench places, not van places
//   dir        where to look from; room: how much space around it
//   views      closer looks: { name, of: a part or [x, y, z, radius], k: how much room, dir, for: parts that open this look first }
//   plain      true where glowing pieces already mean something, so the part you came from is not painted orange
//   inputs     { k, type: range | pick | switch | push, name, min, max, v, auto (per second, for Run), loop, go: false (does not start by itself), say }
//   setup(s)          before anything stands on the bench, for mechanisms that choose their parts by the part you came from
//   init(rig, s, J)   once. J holds the pivots and paths of assets/joints.json, read from the files that draw the parts
//   step(s, dt)       what has a memory; returns true while it goes on.  live: always moving
//   pose(rig, s, J, dt)   where everything stands for the state s. Every grip starts at rest, so this has to give the whole motion
//   tell(s), meters(s)    what the panel says about it
//
// Rules: motion follows from the model's own pivots and lengths; numbers come from a source or are called typical or estimated in the note.
import { BODY } from './works/body.js';
import { CHASSIS } from './works/chassis.js';
import { ENGINE } from './works/engine.js';
import { POWER } from './works/power.js';

export const WORKS = [...ENGINE, ...CHASSIS, ...BODY, ...POWER];
