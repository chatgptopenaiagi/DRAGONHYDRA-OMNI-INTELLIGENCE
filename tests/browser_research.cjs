/* Run with node --test tests/browser_research.cjs */
"use strict";
const {test} = require("node:test");
const assert = require("node:assert/strict");
const R = require("../docs/playground/research.js");
const result = (day, homeGoals=1, awayGoals=0) =>
  ["2020-01-"+String(day).padStart(2,"0"), "League", "2019-20", "Home "+day, "Away "+day, homeGoals, awayGoals, 1];
const close = (x,y,tolerance=1e-10)=>assert.ok(Math.abs(x-y)<tolerance,x+" != "+y);

test("Decimal, fractional, probability and signed American odds agree",()=>{
  close(R.decimalOdds("3/2","fractional"),2.5);
  close(R.decimalOdds("+150","american"),2.5);
  close(R.decimalOdds("-200","american"),1.5);
  close(R.decimalOdds("40","probability"),2.5);
  assert.equal(R.fractional(2.5),"3/2");
  for(const value of [0,1,-2,Infinity,NaN,"", "garbage"])assert.throws(()=>R.decimalOdds(value));
  for(const prob of ["0","100","-1","101"])assert.throws(()=>R.decimalOdds(prob,"probability"));
});
test("Three-way overround and normalized probabilities",()=>{
  const prices=R.market([2,3,4]);
  close(prices.margin,100/12);
  close(prices.normalized[0],6/13);
  close(prices.normalized.reduce((a,b)=>a+b),1);
});
test("Descriptive statistics sum goals and score the visiting team correctly",()=>{
  const rows=[["2020-01-01","League","2019-20","A","B",1,0,1],["2020-01-08","League","2019-20","B","A",2,2,1]];
  const s=R.summary(rows), team=R.stats(rows,"A");
  assert.deepEqual(s.outcomes,[1,1,0]); assert.equal(s.goals,5);assert.equal(s.over,1);assert.equal(s.both,1);
  assert.equal(team.w,1);assert.equal(team.gf,3);assert.equal(team.ga,2);assert.equal(team.ppg,2);assert.equal(team.form,"W D");
});
test("Out-of-time holdout with a boundary-date tie matches independent Brier arithmetic",()=>{
  const rows=Array.from({length:20},(_,i)=>result(i+1));
  rows[15]=[...rows[15]]; rows[15][0]=rows[16][0]; // Same calendar date goes entirely to holdout.
  const holdout=R.validate(rows);
  assert.equal(holdout.nTrain,15);assert.equal(holdout.nTest,5);assert.equal(holdout.cut,"2020-01-17");
  close(holdout.pooled[0],16/18); close(holdout.scores[0].brier,2/3,.00051);
  close(holdout.scores[1].brier,(1-16/18)**2+2*(1/18)**2,.00051);
  close(holdout.scores[1].logLoss,-Math.log(16/18),.00051);
});
test("CSV escaping, duplicate handling and conflict rejection are atomic",()=>{
  const content='date,league,season,home,away,hg,ag\r\n2020-01-02,L,S,"FC ""A"", R",B,1,1';
  const records=R.parseImport(content,"csv");assert.equal(records[0][3],'FC "A", R');
  const existing=R.merge([],records,1).added;
  assert.deepEqual(R.merge(existing,records,2),{added:[],duplicates:1});
  const conflict=[...records[0]];conflict[5]=0;
  assert.throws(()=>R.merge(existing,[result(3),conflict],2),/Conflicting/);assert.equal(existing.length,1);
  assert.throws(()=>R.parseImport(content.replace("2020-01-02","2020-02-30"),"csv"),/real date/);
  assert.throws(()=>R.parseImport(content.replace(",1,1",",,1"),"csv"),/whole numbers/);
});
