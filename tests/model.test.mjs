import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import test from 'node:test'
import {address,exact,records,filter,calendar,earlyYears,comparison,days,csv} from '../web/model.mjs'
const edition=JSON.parse(readFileSync(new URL('../web/data/2026-12-24.json',import.meta.url)))
const all=records(edition)
const entry=text=>exact(all,text)
test('the selected date type must be available on both sides',()=>{
 assert.deepEqual(comparison(entry('.quebec'),entry('.xyz')),{kind:'delegated',difference:-56})
 assert.deepEqual(comparison(entry('.fido'),entry('.rogers')),{kind:'delegated',difference:0})
 assert.equal(comparison(entry('ca'),entry('com')).kind,'created')
 assert.equal(comparison(entry('web'),entry('merck')).kind,null)
 assert.equal(days(entry('ca').created,'1988-01-12'),243)
})
test('archive labels, local URL parsing, invalid names and internationalized forms',()=>{
 assert.equal(address('https://example.CA/path/?bad=.net'),'ca')
 assert.equal(address('example.org.:443/path'),'org')
 for(const s of ['.','', '198.51.100.1','user@org','b ad','https://[::1]'])assert.equal(address(s),'')
 assert.equal(entry('游戏').key,'xn--unup4y')
 assert.equal(entry('例子。游戏').key,'xn--unup4y')
 assert.equal(entry('.xn--unup4y').display,'游戏')
 assert.equal(entry('https://no-visitor-data.invalid'),undefined)
})
test('source coverage and rolling sums, including empty months',()=>{
 assert.equal(new Set(all.map(r=>r.key)).size,1590)
 const m=calendar(all)
 assert.equal(m[0].stamp,'2013-10')
 assert.equal(m.at(-1).stamp,'2022-04')
 assert.equal(m.at(-1).total,1235)
 assert.equal(m.reduce((n,t)=>n+t.retired,0),134)
 assert.equal(m.find(t=>t.stamp==='2014-04').entries.length,58)
 assert.equal(m.find(t=>t.stamp==='2016-07').entries.length,78)
 assert.equal(m.find(t=>t.stamp==='2021-03').entries.length,0)
 assert.equal(all.reduce((n,r)=>n+r.reports.length,0),1639)
 assert.equal(all.filter(v=>v.created).length,338)
 for(const report of all.flatMap(v=>v.reports)){
  assert.match(report[0],/^\d{4}-\d\d-\d\d$/)
  assert.match(report[2],/^\/reports\/(?:tld-transfer|c\.2\.9\.2\.d)\/[a-z0-9-]+$/)
 }
})
test('surviving records by year exclude retired labels even if a date is known',()=>{
 const m=earlyYears(all)
 assert.equal(m.at(-1).total,311)
 const canada=m.find(t=>t.stamp==='1987')
 assert.equal(canada.entries.length,10)
 assert.ok(canada.entries.includes(entry('ca')))
 assert.equal(earlyYears([{...entry('ca'),status:'Retired'}]).length,0)
})
test('the timeline expands for future records and preserves empty periods',()=>{
 const next={...entry('quebec'),key:'newexample',delegated:'2026-01-01'}
 const expanded=calendar([...all,next])
 assert.equal(expanded.at(-1).stamp,'2026-01')
 assert.equal(expanded.at(-1).total,1236)
 assert.equal(expanded.at(-2).entries.length,0)
})
test('filtering and exports preserve the two sources and scope',()=>{
 const titles=filter(all,'','round','Retired','new')
 assert.equal(titles.length,134)
 assert.ok(titles[0].delegated>=titles.at(-1).delegated)
 assert.equal(csv(titles).trim().split('\r\n').length,135)
 assert.equal(filter(all,'coolcode.ca','','','name')[0].key,'ca')
 assert.equal(filter(all,'游戏','idn','Active','name')[0].key,'xn--unup4y')
 assert.ok(filter(all,'','Country Code','Active','early').every(r=>r.kind==='Country Code'))
 assert.equal(filter(all,'','','Active','early')[0].created,'1985-01-01')
})
