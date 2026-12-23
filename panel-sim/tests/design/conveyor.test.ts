import { PRESETS } from '../../src/design/need';
import { designSuite } from '../design-helpers';
designSuite('Conveyor and pump on CLICK', () => PRESETS.find(p => p.id === 'conveyor')!.make());
