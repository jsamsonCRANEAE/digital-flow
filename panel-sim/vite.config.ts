import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { viteSingleFile } from 'vite-plugin-singlefile';
import { physAssets } from './scripts/phys-assets.mjs';

// One self-contained HTML file: open it from disk, a shop-floor share or a USB stick with no server.
// Only the films (public/) and the Modelica engine (phys/, 56 MB) sit beside it, and are fetched when asked for.
export default defineConfig({ base: './', plugins: [react(), viteSingleFile(), physAssets()], worker: { format: 'es', plugins: () => [physAssets()] }, build: { chunkSizeWarningLimit: 4000 }, server: { port: 5173 } });
