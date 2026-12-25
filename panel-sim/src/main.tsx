import { createRoot } from 'react-dom/client';
import { App } from './ui/App';
import { app } from './ui/store';
import { getSpace, setSpace, useSpace } from './ui/space';
import { LabApp } from './lab/LabApp';
import { BenchApp } from './bench/BenchApp';
import { bench } from './bench/store';
import { isLab, labs, tidy } from './lab/store';
import { QuietMoments } from './quiet/Quiet';
import { PadLayer } from './pad/Pad';
import './ui/style.css';
import './lab/lab.css';
import './bench/bench.css';

// Hosted copies reload when a new version is published: carry the open work across.
const hot = window.claude?.hot;
hot?.snapshot?.(() => ({ pr: app.pr, lab: labs.lab, bench: bench.snapshot, space: getSpace() }));
hot?.ready?.(d => {
  if (d?.space) setSpace(d.space);
  if (d?.bench) try { bench.restore(d.bench); } catch { /* a part no longer exists: keep the default */ }
  if (isLab(d?.lab) && JSON.stringify(d.lab) !== JSON.stringify(labs.lab)) try { labs.open(tidy(d.lab), true); } catch { /* equipment that no longer exists: keep the default */ }
  if (d?.pr && JSON.stringify(d.pr) !== JSON.stringify(app.pr)) try { app.open(d.pr); } catch { /* a part no longer exists: keep the default */ }
});

const SPACES = { lab: LabApp, panel: App, bench: BenchApp };
const Root = () => { const S = SPACES[useSpace()]; return <><S /><QuietMoments /><PadLayer /></>; };
createRoot(document.getElementById('root')!).render(<Root />);
