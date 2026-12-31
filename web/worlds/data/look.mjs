// What is in an incident file, in words.   node data/look.mjs public/incident.json
import fs from 'fs'
globalThis.fetch = async f => ({ json: async () => JSON.parse(fs.readFileSync(f, 'utf8')) })
const { load } = await import('./incident.js')
const i = await load(process.argv[2]), say = r => r.order.map(p => `${p} ${r.hurtFrom[p]}s`).join(', ')
console.log(`REAL ${i.raw.real.run}  from ${i.real.first}s to ${i.real.last}s\n  hurt first: ${say(i.real)}\n  signs: ${i.real.cells.map(c => `${c.part} ${c.signal}${c.way > 0 ? '+' : '-'}${c.size.toFixed(1)}@${c.minute}`).join(', ')}`)
for (const s of i.suspects) { const c = i.compare(s); console.log(`${s.run}  "${s.words}"  distance ${s.distance}  same signs ${s.held}/${s.of} (here ${c.filter(x => x.same).length}/${c.length})\n  hurt first: ${say(s)}`) }
