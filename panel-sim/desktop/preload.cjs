// The few things the page may ask of the program around it. Nothing else of the computer is within its reach.
const { contextBridge, ipcRenderer } = require('electron');
const ask = (w, ...a) => ipcRenderer.invoke('dryrun', w, ...a);
contextBridge.exposeInMainWorld('dryrunApp', {
  list: () => ask('list'), read: n => ask('read', String(n)), save: (n, d) => ask('save', String(n), d), folder: () => ask('folder'), full: () => ask('full'), quit: () => ask('quit'),
  linkState: () => ask('linkState'), linkStart: open => ask('linkStart', !!open), linkStop: () => ask('linkStop'),
});
