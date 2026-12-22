import { createRoot } from 'react-dom/client';
import { App } from './ui/App';
import { app } from './ui/store';
import './ui/style.css';

// Hosted copies reload when a new version is published: carry the open project across.
const hot = window.claude?.hot;
hot?.snapshot?.(() => ({ pr: app.pr }));
hot?.ready?.(d => { if (d?.pr && JSON.stringify(d.pr) !== JSON.stringify(app.pr)) try { app.open(d.pr); } catch { /* a part no longer exists: keep the default */ } });

createRoot(document.getElementById('root')!).render(<App />);
