/** A value at an ambient, from [degC, value] points. Flat below the first point, nothing past the last. */
export const curveAt = (pts: [number, number][], t: number) => {
  if (t <= pts[0][0]) return pts[0][1];
  for (let i = 1; i < pts.length; i++) if (t <= pts[i][0]) { const [x0, y0] = pts[i - 1], [x1, y1] = pts[i]; return y0 + ((t - x0) * (y1 - y0)) / (x1 - x0); }
  return 0;
};
/** Share of full current left at a temperature: all of it up to the first figure, falling in a line to the last. */
export const derateAt = (d: [from: number, to: number, share: number] | undefined, t: number) => (!d || t <= d[0] ? 1 : t >= d[1] ? (t > d[1] ? 0 : d[2]) : 1 - ((1 - d[2]) * (t - d[0])) / (d[1] - d[0]));
