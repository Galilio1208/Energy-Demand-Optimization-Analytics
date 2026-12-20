"""Generate a self-contained scenario dashboard from the summer backtest."""

import json
from pathlib import Path

import pandas as pd

import analysis as model


def scenarios():
    """Check the browser's inputs against both published summary tables."""
    data = model.load()
    annual = pd.read_csv(model.OUT / "annual.csv")
    sensitivity = pd.read_csv(model.OUT / "sensitivity.csv")
    expected = pd.MultiIndex.from_product([
        model.POLICIES, (8, 12, 16), (100, 150, 200, 250, 300, 400), (0.70, 0.85, 1.0)
    ])
    index = pd.MultiIndex.from_frame(sensitivity[["policy", "cap", "usd_per_mwh", "delivery"]])
    if (sensitivity.isna().any().any() or not index.is_unique
            or len(index) != len(expected) or not index.isin(expected).all()):
        raise ValueError("Missing, duplicate or unexpected sensitivity cases")
    frames = []
    for budget in [8, 12, 16]:
        _, calculated = model.backtest(data, budget)
        if budget == model.BUDGET:
            pd.testing.assert_frame_equal(annual, calculated, check_dtype=False)
            calculated = annual
        for row in sensitivity[sensitivity.cap == budget].itertuples():
            group = calculated[calculated.policy == row.policy]
            pnl = model.margin(group.hits, group.calls, cost=row.usd_per_mwh,
                               delivery=row.delivery)
            if (abs(row.avg_calls - group.calls.mean()) > 0.006
                    or abs(row.avg_hits - group.hits.mean()) > 0.006
                    or abs(row.mean_usd_per_mw - pnl.mean()) > 0.006
                    or abs(row.worst_usd_per_mw - pnl.min()) > 0.006):
                raise ValueError(f"Scenario differs from published summary for {row}")
        frames.append(calculated.assign(cap=budget))
    return {
        "fee": model.FEE, "credit": model.CREDIT, "hours": model.BLOCK,
        "targets": model.TARGETS, "cost": model.COST, "cap": model.BUDGET,
        "delivery": round(100 * model.DELIVERY),
        "rows": pd.concat(frames)[["year", "policy", "cap", "calls", "hits"]].to_dict("records"),
    }


PAGE = r'''<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Summer peak response | California ISO</title>
<style>
:root{--ink:#122f34;--mute:#51696e;--line:#d6e1e1;--wash:#f1f5f4;--fixed:#087a72;--paced:#c65220;--nav:#0b3137}
*{box-sizing:border-box}
body{margin:0;background:var(--wash);color:var(--ink);font:15px/1.45 "Segoe UI",Arial,sans-serif;font-variant-numeric:tabular-nums}
.wrap{width:min(1220px,93%);margin:auto}
header{background:var(--nav);color:white}
header .wrap,.row,.actions,.tag{display:flex;align-items:center;justify-content:space-between;gap:15px}
header .wrap{padding:14px 0}
.tag,.eyebrow{font-size:12px;letter-spacing:1.5px;text-transform:uppercase;font-weight:700}
.region{color:#b6d4d4;font-weight:500;letter-spacing:.5px;border-left:1px solid #537276;padding-left:16px}
button,input,label{cursor:pointer}
button{font:inherit;font-size:13px;font-weight:600;color:var(--ink);background:transparent;border:0;padding:6px 9px;border-radius:5px}
button:hover{background:#dae9e6}
button:focus-visible,input:focus-visible,summary:focus-visible,input:focus-visible+span{outline:3px solid #2872da;outline-offset:2px}
#download{border:1px solid #729293;color:white;padding:7px 14px;display:flex;align-items:center;gap:8px}
#download:hover{background:#285960}
h1,h2,p,fieldset{margin:0}
h1{font-size:clamp(31px,3.2vw,46px);letter-spacing:-1.5px;line-height:1.14}
h2{font-size:20px;letter-spacing:-.5px}
.intro{margin:30px 0 22px;display:grid;grid-template-columns:1fr 1fr;align-items:center;gap:25px}
.eyebrow{color:#156861;margin-bottom:7px}
#insight{font-size:clamp(16px,1.45vw,19px);border-left:3px solid #74b6a9;padding:1px 0 1px 20px;line-height:1.5;text-wrap:pretty}
.panel{background:white;border:1px solid var(--line);border-radius:12px;padding:22px 24px}
#summary{display:grid;grid-template-columns:repeat(4,1fr);padding:18px 0}
.kpi{padding:0 22px}
.kpi+.kpi{border-left:1px solid var(--line)}
.kpi h2{font-size:14px;color:var(--mute);font-weight:500;letter-spacing:0;margin-bottom:6px}
.pair{display:flex;align-items:center;justify-content:space-between;font-size:13px;font-weight:600;margin-top:3px;gap:6px}
.pair strong{font-size:clamp(19px,1.8vw,25px);line-height:1.25;letter-spacing:-.6px}
.fixed{color:var(--fixed)}
.paced{color:#ac4317}
.mark:before{content:"";display:inline-block;width:10px;height:10px;background:var(--fixed);border-radius:50%;margin-right:7px}
.paced.mark:before{background:var(--paced);border-radius:1px}
.grid{display:grid;grid-template-columns:2fr 1fr;gap:18px;margin:18px 0}
.sub{color:var(--mute);font-size:13px;margin-top:4px}
.choices{display:flex;border:1px solid var(--line);border-radius:7px;background:var(--wash);padding:3px;gap:2px}
.choices label{flex:1;text-align:center}
.choices input{width:1px;height:1px;position:absolute;opacity:0}
.choices span{font-size:13px;font-weight:600;display:block;padding:6px 11px;border-radius:5px;color:#425e60;white-space:nowrap}
.choices input:checked+span{background:var(--nav);color:white}
.choices input:not(:checked)+span:hover{background:#deebe8}
#chart{margin:22px 5px 2px;display:grid;grid-template-columns:50px 1fr;position:relative;row-gap:12px}
.year{font-size:14px;font-weight:600;align-self:center}
.band{display:grid;gap:5px;padding:4px 0}
.track{position:relative;height:21px}
.bar{position:absolute;height:100%;min-width:1px;background:var(--fixed);border-radius:2px}
.bar.paced{background:var(--paced)}
.track strong{position:absolute;top:50%;transform:translateY(-50%);font-size:13px;white-space:nowrap}
.axis{position:absolute;left:50px;top:0;bottom:0;right:0}
.tick{position:absolute;top:22px;bottom:0;border-left:1px dashed var(--line)}
.tick.zero{border-left:1px solid #8ea5a7}
.tick span{position:absolute;top:-23px;transform:translateX(-50%);font-size:12px;color:var(--mute);white-space:nowrap}
.legend{display:flex;gap:18px;margin-top:18px;font-size:13px;font-weight:600}
.control{margin:17px 0 7px;font-weight:600;font-size:14px}
.control output{color:#02675e}
input[type=range]{width:100%;accent-color:var(--fixed);display:block;margin:0;height:21px}
.bounds{font-size:12px;color:var(--mute)}
#reset{color:#156861}
.switch{border-top:1px solid var(--line);padding-top:13px;margin-top:18px;font-size:14px}
#break{margin:4px 0 0;color:var(--mute);line-height:1.4}
.tablewrap{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:14px;text-align:right;margin-top:12px}
th,td{padding:10px 12px;border-bottom:1px solid var(--line);white-space:nowrap}
thead th{font-weight:500;font-size:13px;color:var(--mute)}
th:first-child,td:first-child{text-align:left}
.chosen{background:#e8f4f0}
.details{margin:18px 0 32px;font-size:14px;line-height:1.65}
summary{cursor:pointer;font-weight:700}
.details p{max-width:100ch;margin:10px 0 0}
footer{font-size:12px;color:var(--mute);margin-bottom:24px}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
@media(max-width:1000px){
 .panel{padding:18px}.kpi{padding:0 15px}.grid{grid-template-columns:1.65fr 1fr}
 .intro{grid-template-columns:1fr 1.2fr}.charttop{flex-wrap:wrap}.pair strong{font-size:19px}
}
@media(max-width:830px){
 .intro,.grid{grid-template-columns:1fr}
 #summary{grid-template-columns:1fr 1fr;row-gap:16px}
 .kpi:nth-child(3){border-left:none}
 #controls{grid-row:1}
 .intro{gap:14px;margin:23px 0 18px}
 .region{display:none}
}
@media(max-width:520px){
 .wrap{width:94%}.panel{padding:16px 12px}.kpi{padding:0 10px}.pair{font-size:12px}
 .pair strong{font-size:17px}.kpi h2{font-size:12px}
 .mark:before{margin-right:4px;width:7px;height:7px}
 .tag{font-size:11px;gap:8px;letter-spacing:1px}
 #download{font-size:12px;padding:6px 8px}
 #chart{grid-template-columns:36px 1fr;margin:20px 2px 0}.axis{left:36px}
 .year,.track strong,.tick span{font-size:11px}.actions{gap:6px}
 th,td{font-size:12px}
}
@media print{.wrap{width:100%}.panel{break-inside:avoid}button{display:none}*{print-color-adjust:exact}}
</style>
<header><div class="wrap">
 <div class="tag"><svg width="39" height="28" viewBox="0 0 39 28" aria-hidden="true"><path d="M1 22h7L15 7l7 15 7-15 7 15" stroke="#90ecd4" fill="none" stroke-width="3.7"/><circle cx="29" cy="6" r="4" fill="#ff996b"/></svg>
 Power markets <span class="region">California ISO</span></div>
 <button type="button" id="download"><svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1v9m-4-4 4 4 4-4M2 11v3h12v-3" stroke="currentColor" stroke-width="1.5" fill="none"/></svg>Export CSV</button>
</div></header>
<main class="wrap">
 <section class="intro">
  <div><div class="eyebrow">July – September &nbsp; / &nbsp; 2022–2025 backtest</div><h1>Summer peak response</h1></div>
  <p id="insight" role="status"></p>
 </section>
 <noscript>Enable JavaScript to calculate the scenarios in this offline report.</noscript>
 <section id="summary" class="panel" aria-label="Policy comparison"></section>
 <div class="grid">
  <section class="panel" aria-labelledby="charttitle">
   <div class="row charttop">
    <div><h2 id="charttitle">Results by summer</h2><p class="sub" id="units"></p></div>
    <div class="choices" role="group" aria-label="Chart metric">
     <label><input type="radio" name="metric" value="margin" checked><span>Margin</span></label>
     <label><input type="radio" name="metric" value="hits"><span>Peak hits</span></label>
     <label><input type="radio" name="metric" value="calls"><span>Calls</span></label>
    </div>
   </div>
   <div id="chart"></div>
   <div class="legend"><span class="fixed mark">Fixed threshold</span><span class="paced mark">Paced threshold</span></div>
  </section>
  <section class="panel" id="controls" aria-labelledby="ctitle">
   <div class="row"><h2 id="ctitle">Contract assumptions</h2><button type="button" id="reset">Reset</button></div>
   <p class="control" id="caplabel">Maximum calls per summer</p>
   <div class="choices" role="group" aria-labelledby="caplabel">
    <label><input type="radio" name="cap" value="8"><span>8 calls</span></label>
    <label><input type="radio" name="cap" value="12" checked><span>12 calls</span></label>
    <label><input type="radio" name="cap" value="16"><span>16 calls</span></label>
   </div>
   <div class="row control"><label for="cost">Curtailment cost</label><output id="price" for="cost"></output></div>
   <input type="range" id="cost" min="100" max="400" step="5">
   <div class="row bounds"><span>$100/MWh</span><span>$400/MWh</span></div>
   <div class="row control"><label for="delivery">Delivered capacity</label><output id="rate" for="delivery"></output></div>
   <input type="range" id="delivery" min="70" max="100" step="1">
   <div class="row bounds"><span>70%</span><span>100%</span></div>
   <div class="switch"><strong>When does the choice change?</strong><p id="break"></p></div>
  </section>
 </div>
 <section class="panel" aria-labelledby="tabletitle">
  <h2 id="tabletitle">Call limits and downside risk</h2>
  <p class="sub">Each row uses the selected cost and delivery rate. The highlighted limit drives the comparison above.</p>
  <div class="tablewrap" tabindex="0" role="region" aria-label="Call limit scenarios">
   <table>
    <thead><tr><th>Seasonal limit</th><th>Fixed mean</th><th>Paced mean</th><th>Fixed worst</th><th>Paced worst</th><th>Higher mean</th></tr></thead>
    <tbody id="limits"></tbody>
   </table>
  </div>
  <p class="sub">Modeled USD per enrolled MW per summer, rounded to the nearest dollar. A negative margin indicates a loss.</p>
 </section>
 <details class="details panel">
  <summary>How to interpret this backtest</summary>
  <p><b>Schedule.</b> Both policies use day-ahead forecast demand and the previous three summers of forecasts. Fixed holds the same threshold all summer. Paced recalculates it as days and calls run out. Neither sees actual demand before making its decision.</p>
  <p><b>Score.</b> A hit covers the actual peak hour on one of the ten highest-demand days that summer. Each call schedules three consecutive hours around the forecast peak hour. The scorecard totals calls and hits across four summers.</p>
  <p><b>Economics.</b> The illustrative contract pays $60 per kW multiplied by the delivered fraction and the share of targets hit. It costs $18 per kW enrolled plus the selected cost per MWh of delivered response. Margin excludes overhead and tax. This is a historical simulation with only four test summers. The observed worst year is no guarantee about future risk.</p>
  <p><b>Policy crossover.</b> Divide the difference in gross credits by the difference in delivered MWh. Above that cost, the extra calls no longer cover their expense. This compares the two rules at one limit. Both can lose money.</p>
 </details>
 <footer>U.S. Energy Information Administration · EIA-930 · California ISO forecasts and adjusted demand, 2019–2025 · Illustrative contract</footer>
</main>
<script>
"use strict";
const data = __MODEL__;
const get = id => document.getElementById(id);
const choice = name => document.querySelector('input[name="'+name+'"]:checked').value;
const money = n => (Math.round(Math.abs(n)+1e-8) && n<0 ? "−" : "")+"$"+Math.round(Math.abs(n)+1e-8).toLocaleString("en-US");
const total = (rows,key) => rows.reduce((s,r)=>s+r[key],0);
function calculate(){
 const cost=+get("cost").value, delivery=+get("delivery").value/100;
 return data.rows.map(r=>({...r, cost, delivery,
   margin: data.credit*1000*delivery*r.hits/data.targets-data.fee*1000-r.calls*data.hours*cost*delivery}));
}
function summarize(rows,cap) {
 return ["Fixed","Paced"].map(policy=>{
   const subset=rows.filter(r=>r.policy===policy && r.cap===cap);
   return {policy,calls:total(subset,"calls"),hits:total(subset,"hits"),
     mean:total(subset,"margin")/subset.length,worst:Math.min(...subset.map(r=>r.margin))};
 });
}
function compare(a,b,key){
 const difference=a[key]-b[key];
 return Math.abs(difference)<0.005?"Tie":difference>0?a.policy:b.policy;
}
function render(){
 const cap=+choice("cap"), metric=choice("metric"), rows=calculate();
 get("price").textContent="$"+get("cost").value+"/MWh";
 get("rate").textContent=get("delivery").value+"%";
 get("cost").setAttribute("aria-valuetext",get("price").textContent);
 get("delivery").setAttribute("aria-valuetext",get("rate").textContent);
 const [a,b]=summarize(rows,cap), winner=compare(a,b,"mean"), floor=compare(a,b,"worst");
 const delta=Math.abs(a.mean-b.mean).toLocaleString("en-US",{minimumFractionDigits:2,maximumFractionDigits:2});
 const lead=winner==="Tie"?"Both rules have the same average margin.":
   "<b>"+winner+"</b> leads by <b>$"+delta+"</b> per MW on average.";
 const risk=floor==="Tie"?"Both rules share the same worst margin.":
   "The worst observed margin is <b>"+money(Math.abs(a.worst-b.worst))+"</b> per MW higher under <b>"+floor+"</b>.";
 get("insight").innerHTML=lead+" "+risk+(Math.max(a.mean,b.mean)<0?" Both average a loss.":"");
 const crossover=(b.hits-a.hits)*data.credit*1000/(data.targets*(b.calls-a.calls)*data.hours);
 const switches = crossover>=100 && crossover<=400;
 get("break").textContent=switches
   ? "Paced earns more on average below $"+crossover.toFixed(2)+"/MWh. Fixed earns more above it."
   : "Paced earns more on average throughout the $100–400/MWh range. The rules tie at $"+crossover.toFixed(2)+"/MWh.";
 get("summary").innerHTML=[["Mean margin / MW","mean"],["Worst margin / MW","worst"],
   ["Peak hits out of 40","hits"],["Total calls","calls"]].map(([label,key])=>
   '<div class="kpi"><h2>'+label+'</h2>'+[a,b].map(r=>'<div class="pair '+r.policy.toLowerCase()+
   '"><span class="mark '+r.policy.toLowerCase()+'">'+r.policy+'</span><strong>'+
   (["mean","worst"].includes(key)?money(r[key]):r[key])+'</strong></div>').join("")+'</div>').join("");
 get("limits").innerHTML=[8,12,16].map(n=>{
   const [fixed,paced]=summarize(rows,n);
   return '<tr class="'+(n===cap?'chosen':'')+'"><th scope="row">'+n+' calls</th>'+
     [fixed.mean,paced.mean,fixed.worst,paced.worst].map(v=>'<td>'+money(v)+'</td>').join("")+
     '<td><b>'+compare(fixed,paced,"mean")+'</b></td></tr>';
 }).join("");
 draw(rows.filter(r=>r.cap===cap),metric,cap);
}
function draw(rows,key,cap){
 const levels=rows.map(r=>r[key]), dollars=key==="margin";
 get("units").textContent={margin:"Modeled margin in USD per enrolled MW",hits:"Peak hours covered out of 10",calls:"Three-hour calls out of "+cap}[key];
 const width=get("chart").clientWidth-(window.innerWidth<=520?36:50);
 const reserve=dollars?Math.min(0.31,Math.max(0.13,69/width)):0.11;
 const min=Math.min(0,...levels),max=dollars?Math.max(0,...levels):key==="hits"?10:cap;
 const range=(max-min)/(1-reserve*(min<0?2:1));
 const left=min-(min<0?reserve*range:0);
 const position=v=>100*(v-left)/range;
 const step=dollars?(range>57000||width<365?20000:10000):key==="hits"?2:4;
 let html='<div class="axis" aria-hidden="true">';
 for (let v=Math.ceil(left/step)*step;v<left+range;v+=step){
   if(v!==0&&(position(v)<3||position(v)>97))continue;
   const label=dollars?(v<0?"−":"")+"$"+(v===0?"0":Math.abs(v)/1000+"k"):v;
   html+='<div class="tick '+(v===0?"zero":"")+'" style="left:'+position(v)+'%"><span>'+label+'</span></div>';
 }
 html+='</div><div></div><div></div>';
 for (const year of [...new Set(rows.map(r=>r.year))]){
   html+='<div class="year">'+year+'</div><div class="band">';
   for(const row of rows.filter(r=>r.year===year)){
     const v=row[key],p=position(v),origin=position(0);
     const anchor=v<0?'right:calc('+(100-p)+'% + 6px)':'left:calc('+p+'% + 6px)';
     html+='<div class="track"><div class="bar '+row.policy.toLowerCase()+'" style="left:'+
       Math.min(origin,p)+'%;width:'+Math.abs(origin-p)+'%"></div><strong style="'+anchor+
       '"><span class="sr">'+row.policy+' </span>'+(dollars?money(v):v)+'</strong></div>';
   }
   html+='</div>';
 }
 get("chart").innerHTML=html;
}
function reset(){
 get("cost").value=data.cost;
 get("delivery").value=data.delivery;
 document.querySelector('[name=cap][value="'+data.cap+'"]').checked=true;
 document.querySelector('[name=metric][value=margin]').checked=true;
 render();
}
function download(){
 const header="cap,policy,year,calls,hits,cost_usd_per_mwh,delivery,margin_usd_per_mw";
 const csv=calculate().map(r=>[r.cap,r.policy,r.year,r.calls,r.hits,r.cost,r.delivery,r.margin.toFixed(2)].join(","));
 const url=URL.createObjectURL(new Blob([[header,...csv].join("\r\n")],{type:"text/csv;charset=utf-8"}));
 const link=document.createElement("a");
 link.href=url;
 link.download="summer-policy-comparison.csv";
 link.click();
 setTimeout(()=>URL.revokeObjectURL(url),2000);
}
document.querySelectorAll("input").forEach(input=>input.addEventListener("input",render));
get("reset").addEventListener("click",reset);
get("download").addEventListener("click",download);
window.addEventListener("resize",render);
reset();
</script>
</html>
'''


if __name__ == "__main__":
    payload = json.dumps(scenarios(), separators=(",", ":")).replace("<", r"\u003c")
    Path(__file__).with_suffix(".html").write_text(
        PAGE.replace("__MODEL__", payload), encoding="utf-8"
    )
