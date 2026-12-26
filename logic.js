// Правила игры: баллы, опыт, монеты, уровни, серия. Без интерфейса, чтобы проверять отдельно: node logic.test.js
const WATER_GOAL = 8, STREAK_MIN = 50;
const REWARD = { task: { xp: 30, coins: 10 }, habit: { xp: 10, coins: 3 }, water: { xp: 2, coins: 1 }, full: { xp: 50, coins: 20 } };

const pad = n => String(n).padStart(2, '0');
const dayKey = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;   // местная дата, не UTC
const shiftKey = (key, days) => { const [y, m, d] = key.split('-').map(Number); return dayKey(new Date(y, m - 1, d + days)); };
const newDay = () => ({ tasks: [0, 1, 2].map(() => ({ t: '', done: false })), h: [], water: 0, score: 0, xp: 0, coins: 0 });

// Пересчитывает итоги дня. Хранятся в самом дне, поэтому правка списка привычек не меняет прошлое.
function recalc(day, habits) {
  day.h = day.h.filter(id => habits.some(x => x.id === id));
  const tasks = day.tasks.filter(x => x.t.trim() && x.done).length, hab = day.h.length;
  const parts = [[60, tasks / 3], [15, day.water / WATER_GOAL]];
  if (habits.length) parts.push([25, hab / habits.length]);
  day.score = Math.round(parts.reduce((s, [w, k]) => s + w * k, 0) / parts.reduce((s, [w]) => s + w, 0) * 100);
  const full = day.score === 100 ? 1 : 0;
  for (const k of ['xp', 'coins']) day[k] = tasks * REWARD.task[k] + hab * REWARD.habit[k] + day.water * REWARD.water[k] + full * REWARD.full[k];
  return day;
}
const maxCoins = habits => 3 * REWARD.task.coins + habits.length * REWARD.habit.coins + WATER_GOAL * REWARD.water.coins + REWARD.full.coins;
const total = (days, k) => Object.values(days).reduce((s, d) => s + d[k], 0);

// Уровень n начинается с 50·n·(n−1) опыта: 0, 100, 300, 600…
function level(xp) {
  const n = Math.floor((1 + Math.sqrt(1 + xp / 12.5)) / 2), from = 50 * n * (n - 1);
  return { n, have: xp - from, need: 100 * n };
}
// Дни подряд с баллом от 50. Сегодняшний день серию не обрывает, пока не закончился.
function streak(days, today) {
  const ok = k => days[k]?.score >= STREAK_MIN;
  let k = ok(today) ? today : shiftKey(today, -1), n = 0;
  while (ok(k)) { n++; k = shiftKey(k, -1); }
  return n;
}
// Незакрытые дела последнего прошлого дня
function leftovers(days, today) {
  const last = Object.keys(days).filter(k => k < today).sort().pop();
  return last ? days[last].tasks.filter(x => x.t.trim() && !x.done).map(x => x.t) : [];
}

// Колесо жизни. Порядок сфер = порядок иконок в assets/spheres.webp. Оценки хранятся по месяцам: { '2026-12': { home: 7 } }, 0 = не оценено
const SPHERES = [
  ['home', 'Дом', 'Порядок, уют, место, куда хочется возвращаться'],
  ['body', 'Тело', 'Сон, еда, движение, самочувствие'],
  ['mind', 'Ум', 'Учёба, книги, новые навыки, ясная голова'],
  ['money', 'Деньги', 'Доход, запас, спокойствие за расходы'],
  ['work', 'Работа', 'Дело по душе, рост, результат'],
  ['love', 'Любовь', 'Близость, внимание, тепло в отношениях'],
  ['family', 'Семья', 'Время с родными, поддержка, общие планы'],
  ['rest', 'Отдых', 'Паузы без телефона, хобби, впечатления'],
].map(([id, t, hint]) => ({ id, t, hint }));
const lastMonth = (wheel, ok) => Object.keys(wheel).filter(ok).sort().pop();
const wheelNow = (wheel, month) => ({ ...wheel[lastMonth(wheel, k => k <= month)] });     // новый месяц начинается с прошлых оценок
const wheelBefore = (wheel, month) => { const k = lastMonth(wheel, k => k < month); return k ? { month: k, marks: wheel[k] } : null; };
function wheelStats(marks) {
  const rated = SPHERES.filter(s => marks[s.id] > 0), v = rated.map(s => marks[s.id]), lo = Math.min(...v), hi = Math.max(...v);
  if (!v.length) return { count: 0, avg: 0, low: [], high: [] };
  return { count: v.length, avg: Math.round(v.reduce((a, b) => a + b) / v.length * 10) / 10, low: rated.filter(s => marks[s.id] === lo), high: rated.filter(s => marks[s.id] === hi) };
}
// Цели на год: { '2027': [{ id, t, s: сфера, n: сколько нужно, k: сколько сделано }] }
function yearPart(year, today) {                       // какая часть года прошла на утро этого дня
  const utc = k => { const [y, m, d] = k.split('-').map(Number); return Date.UTC(y, m - 1, d) / 864e5; };
  const from = utc(year + '-01-01'), len = utc(+year + 1 + '-01-01') - from, gone = utc(today) - from;
  return { len, gone: Math.min(len, Math.max(0, gone)), before: Math.max(0, -gone), part: Math.min(1, Math.max(0, gone / len)) };
}
const goalYears = (goals, now) => [...new Set([...Object.keys(goals).filter(y => goals[y].length), String(now), String(+now + 1)])].sort();
const amount = (v, max = 999) => Math.min(max, Math.max(1, Math.round(+v) || 1));
const plural = (n, one, few, many) => { const a = n % 10, b = n % 100; return a === 1 && b !== 11 ? one : a >= 2 && a <= 4 && (b < 12 || b > 14) ? few : many; };

if (typeof module !== 'undefined') module.exports = { WATER_GOAL, REWARD, dayKey, shiftKey, newDay, recalc, maxCoins, total, level, streak, leftovers, plural, SPHERES, wheelNow, wheelBefore, wheelStats, yearPart, goalYears, amount };
