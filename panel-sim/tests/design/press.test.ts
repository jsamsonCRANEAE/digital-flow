import { PRESETS } from '../../src/design/need';
import { designSuite } from '../design-helpers';
designSuite('Heated press on 480 V', () => PRESETS.find(p => p.id === 'heat')!.make());
