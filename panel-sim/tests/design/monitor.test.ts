import { PRESETS } from '../../src/design/need';
import { designSuite } from '../design-helpers';
designSuite('Monitoring box', () => PRESETS.find(p => p.id === 'monitor')!.make());
