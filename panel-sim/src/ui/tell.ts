let out: (s: string) => void = () => {};
/** A short word at the foot of the screen, in whichever workspace is open. The page sets where it goes. */
export const tell = (s: string) => out(s);
export const heard = (f: (s: string) => void) => { out = f; };
