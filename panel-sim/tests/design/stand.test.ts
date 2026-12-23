import { PRESETS } from '../../src/design/need';
import { designSuite } from '../design-helpers';
designSuite('Test stand on cRIO', () => PRESETS.find(p => p.id === 'stand')!.make());
