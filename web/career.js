// What you have done: medals for time, a level, totals over all days, and one run a day for everybody.
import { RESORTS, resort } from './resorts.js';
export const idOf = (r, res = resort) => `${res.id}/${r.ref}-${r.col}`;                       // two pistes can share a name in two colours
export const MEDALS = ['Gold', 'Silver', 'Bronze'];
// gold is a strong, clean descent; the speed asked for follows the average gradient
export function targets(r) { const g = Math.max(0, r.top - r.bottom) / Math.max(1, r.len), v = Math.max(7.5, Math.min(17.5, 6 + 40 * g)), t = r.len / v; return [t, t * 1.32, t * 1.85].map(x => Math.round(x)); }
export const goals = r => [150, 80, 35].map(x => Math.round(r.len / 100 * x / 50) * 50); // a park is ridden for points, not for time
export const medal = (r, t) => { if (!t) return -1; if (r.col === 'park') return goals(r).findIndex(x => t >= x); const i = targets(r).findIndex(x => t <= x); return i; };
export const LIFE = { drop: 0, dist: 0, runs: 0, lifts: 0, top: 0, score: 0, falls: 0, time: 0, races: 0, wins: 0 };
const RANK = [[1, 'First timer'], [3, 'Holiday skier'], [6, 'Weekender'], [10, 'Season pass'], [15, 'Local'], [21, 'Piste crew'], [28, 'Freerider'], [36, 'Mountain guide'], [45, 'Legend']];
export function level(cfg) { const l = { ...LIFE, ...cfg.life }, m = Object.values(cfg.medals || {}).reduce((s, i) => s + [600, 350, 200][i], 0), xp = l.drop * .5 + l.score * .15 + l.runs * 60 + m + l.wins * 300 + (cfg.mis?.n || 0) * 150 + Object.keys(cfg.tricks || {}).length * 80, n = Math.floor(Math.sqrt(xp / 220)) + 1, a = (n - 1) ** 2 * 220, b = n ** 2 * 220; return { n, f: (xp - a) / (b - a), left: Math.ceil(b - xp), name: RANK.filter(([k]) => n >= k).at(-1)[1] }; }
export function tally(cfg, res) { const out = [0, 0, 0]; for (const [k, i] of Object.entries(cfg.medals || {})) if (k.startsWith(res.id + '/')) out[i]++; return { medals: out, done: Object.keys(cfg.done || {}).filter(k => k.startsWith(res.id + '/')).length }; }
// the same run for everyone on the same date
export function daily(d = new Date()) { const n = Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 864e5), L = RESORTS.flatMap(r => (r.daily || []).map(([k, name]) => ({ r, k, name }))), i = (n * 7919) % L.length; return { ...L[i], day: n }; }
