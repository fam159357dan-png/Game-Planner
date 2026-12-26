const assert = require('node:assert');
const L = require('./logic.js');
const habits = [{ id: 'a', t: 'A' }, { id: 'b', t: 'B' }];
const day = (tasks, h, water) => L.recalc({ ...L.newDay(), tasks: [0, 1, 2].map(i => ({ t: 'дело', done: i < tasks })), h, water }, habits);

assert.equal(day(0, [], 0).score, 0);
assert.equal(day(1, [], 0).score, 20);
assert.equal(day(3, ['a'], 8).score, 88);
assert.deepEqual((({ score, xp, coins }) => ({ score, xp, coins }))(day(3, ['a', 'b'], 8)), { score: 100, xp: 176, coins: 64 });
assert.equal(day(3, ['a', 'b'], 8).coins, L.maxCoins(habits));
assert.equal(day(3, ['a', 'b'], 7).score, 98);                                   // 100 только при полном дне
assert.deepEqual(day(0, ['a', 'удалена'], 0).h, ['a']);
assert.equal(L.recalc({ ...L.newDay(), tasks: [{ t: ' ', done: true }], water: 0 }, habits).score, 0);   // пустое дело не считается
assert.equal(L.recalc({ ...day(3, [], 8) }, []).score, 100);                     // без привычек 100 тоже достижимо

assert.deepEqual([0, 99, 100, 299, 300, 600].map(x => L.level(x).n), [1, 1, 2, 2, 3, 4]);
assert.deepEqual(L.level(130), { n: 2, have: 30, need: 200 });

const s = v => ({ score: v });
assert.equal(L.streak({ '2026-12-31': s(50), '2027-01-01': s(90) }, '2027-01-01'), 2);   // через Новый год
assert.equal(L.streak({ '2026-12-30': s(70), '2026-12-31': s(70), '2027-01-01': s(10) }, '2027-01-01'), 2);
assert.equal(L.streak({ '2026-12-29': s(70), '2026-12-31': s(70) }, '2027-01-01'), 1);
assert.equal(L.streak({}, '2027-01-01'), 0);

assert.deepEqual(L.leftovers({ '2026-12-20': { tasks: [{ t: 'старое', done: false }] }, '2026-12-25': { tasks: [{ t: 'x', done: true }, { t: 'y', done: false }] } }, '2026-12-26'), ['y']);
assert.deepEqual([1, 2, 5, 11, 21, 112].map(n => L.plural(n, 'день', 'дня', 'дней')), ['день', 'дня', 'дней', 'дней', 'день', 'дней']);
const W = { '2026-11': { home: 4, rest: 2 }, '2026-12': { home: 7, rest: 2, body: 0 } };
assert.deepEqual(L.wheelNow(W, '2027-01'), W['2026-12']);                            // новый месяц продолжает прошлый
assert.notEqual(L.wheelNow(W, '2026-12'), W['2026-12']);                             // копия: правка не меняет прошлый месяц
assert.deepEqual(L.wheelNow({}, '2026-12'), {});
assert.equal(L.wheelBefore(W, '2026-12').month, '2026-11');
assert.equal(L.wheelBefore(W, '2026-11'), null);
const st = L.wheelStats(W['2026-12']);                                               // неоценённая сфера в среднее не входит
assert.deepEqual([st.count, st.avg, st.low[0].id, st.high[0].id], [2, 4.5, 'rest', 'home']);
assert.equal(L.wheelStats({}).count, 0);
assert.deepEqual(L.yearPart('2026', '2026-12-26'), { len: 365, gone: 359, before: 0, part: 359 / 365 });
assert.deepEqual(L.yearPart('2027', '2026-12-26'), { len: 365, gone: 0, before: 6, part: 0 });
assert.deepEqual([L.yearPart('2028', '2028-12-31').gone, L.yearPart('2026', '2027-02-01').part], [365, 1]);   // високосный и прошедший год
assert.deepEqual(L.goalYears({ '2025': [{}], '2024': [] }, 2026), ['2025', '2026', '2027']);
assert.deepEqual(['12', '', '-3', '5000', '2.6'].map(v => L.amount(v)), [12, 1, 1, 999, 3]);
const trail = require('./assets/trail.js');                                          // по точке на каждый балл, всё внутри картинки
assert.equal(trail.length, 101);
assert.ok(trail.every(([x, y, z]) => x > 40 && x < 920 && y > 100 && y < 1180 && z > .5 && z < 2));
console.log('ok');
