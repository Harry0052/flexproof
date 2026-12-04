'use strict';
const $ = id => document.getElementById(id);
const fmt = (value, unit='kWh', digits=4) => {
  if (value == null) return 'Unavailable';
  const places = digits ?? 4;
  const text = value.toLocaleString('en-US', {minimumFractionDigits: places, maximumFractionDigits: places});
  if (!unit) return text;
  return unit === '%' ? text + unit : `${text} ${unit}`;
};
const signed = (value, unit, digits) => value > 0 ? '+' + fmt(value, unit, digits) : fmt(value, unit, digits);
const node=(tag,text)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;return e;};
const human= t => t.replace('T',' ').slice(0,16);
function svg(tag,attributes,text) {
  const e=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for(const [k,v] of Object.entries(attributes))e.setAttribute(k,v);
  if(text!==undefined)e.textContent=text;
  return e;
}
function plot(rows) {
  const graph=$('chart');
  graph.replaceChildren(svg('title',{id:'plot-title'},'Measured and baseline energy'),
    svg('desc',{id:'plot-desc'},'Paired bars show measured and estimated kilowatt-hours. A missing measured interval is displayed as missing, not zero.'));
  const right=730, left=54, top=18, bottom=173, width=(right-left)/rows.length;
  const peak=Math.max(4,...rows.flatMap(r=>[r.baseline??0,r.observed??0]));
  const ceiling=Math.ceil(peak/4)*4;
  const y=v=>bottom-(bottom-top)*v/ceiling;
  for(let i=0;i<=4;i++) {
    const v=ceiling*i/4;
    graph.append(svg('line',{x1:left,y1:y(v),x2:right,y2:y(v),stroke:'#cbd8d0'}),
      svg('text',{x:left-8,y:y(v)+4,'text-anchor':'end'},String(v)));
  }
  const bar=Math.min(54,width*.28);
  for(const [i,r] of rows.entries()){
    const mid=left+width*(i+.5);
    for(const [value,x,fill] of [[r.baseline,mid-bar-2,'#346f63'],[r.observed,mid+2,'#9d622b']]) {
      if(value===null) {graph.append(svg('text',{x:x+bar/2,y:bottom-8,'text-anchor':'middle'},'Missing')); continue;}
      graph.append(svg('rect',{x,y:y(value),width:bar,height:bottom-y(value),fill,rx:2}));
    }
    graph.append(svg('text',{x:mid,y:201,'text-anchor':'middle'},r.timestamp.slice(11,16)));
  }
}
function tile(label,value) {
  const tile=node('div');
  tile.append(node('span',label),node('b',value));
  return tile;
}
function renderFinding(d) {
  const h = d.headline;
  if (!h) return;
  $('finding-count').textContent = h.count_label;
  $('finding-title').textContent = h.title;
  $('finding-body').textContent = h.body;
  $('finding-rows').textContent = h.rows_label;
  $('finding-meter').textContent = h.meter;
  $('finding-sha').textContent = d.source_sha256;
  $('finding-facts').replaceChildren(...h.facts.map(item => {
    const wrap = node('div');
    wrap.append(node('dt', item.label), node('dd', item.value));
    return wrap;
  }));
}
function render(w,i){
  $('scope').textContent=`${human(w.start)} to ${human(w.end)} · ${w.complete_hours} of ${w.hours} observed hours · source clock`;
  const messages=$('outcome');
  const good=w.status==='available';
  const data=w.summary;
  const range=data?.historical_error_sensitivity_kwh;
  const crosses = range && range[0] < 0 && range[1] > 0;
  messages.classList.toggle('bad',!good);
  messages.textContent = good
    ? 'Estimate available · Difference from baseline, not a verified curtailment.' +
      (crosses ? ' The sensitivity range crosses zero, so the sign is not robust.' : '')
    : 'Insufficient evidence · ' + w.issues.map(e => `${e.reason} at ${human(e.timestamp)}`).join('; ') + '.';
  $('metrics').replaceChildren(
    tile('Signed energy difference',signed(data?.signed_delta_kwh,'kWh')),
    tile('Average demand difference',signed(data?.mean_delta_kw,'kW')),
    tile('Past-error sensitivity', range ? `${signed(range[0], '', 5)} to ${signed(range[1], 'kWh', 5)}` : 'Unavailable'),
  );
  $('intervals').replaceChildren(...w.intervals.map(r=>{
    const tr=node('tr'),th=node('th',r.timestamp.slice(11,16));
    th.scope='row';
    tr.append(th,node('td',fmt(r.baseline)),node('td',fmt(r.observed)),node('td',signed(r.delta,'kWh')));
    return tr;
  }));
  plot(w.intervals);
  $('export').href=`window-${i+1}.csv`;
  const d=w.diagnostics;
  const historical=$('quality');
  if(d?.rmse_kwh!=null){
    const metrics=node('div');metrics.className='metrics';
    metrics.append(tile('Median baseline RMSE',fmt(d.rmse_kwh)),tile('Mean comparator RMSE',fmt(d.comparator_rmse_kwh)),
      tile('Completed historical windows',String(d.complete_placebo_windows)));
    historical.replaceChildren(metrics,node('p',`Normalized RMSE ${fmt(d.cvrmse_pct,'%')}; normalized signed bias ${signed(d.nmbe_pct,'%')}. The displayed sensitivity uses the full observed envelope of earlier-window errors. It is not a calibrated prediction or confidence interval.`));
  }else historical.replaceChildren(node('p',good?'Too few complete historical windows to estimate error sensitivity.':'No window-wide estimate is made when measured inputs are incomplete.'));
  $('history').replaceChildren(...w.intervals.map(r=>{
    const group=node('section');
    group.append(node('h3',human(r.timestamp)));
    const list=node('ul');
    for(const [when,kwh] of r.sample)list.append(node('li',`${human(when)} · ${fmt(kwh)}`));
    group.append(list);
    return group;
  }));
}
fetch('evidence.json').then(r=>{if(!r.ok)throw Error('Missing data');return r.json();}).then(d=>{
  if(d.schema!=='flexproof.evidence.v1'||!d.windows.length||!d.headline)throw Error('Unexpected schema');
  renderFinding(d);
  const select=$('window');
  select.replaceChildren(...d.windows.map((w,i)=>{const opt=node('option',w.label);opt.value=String(i);return opt;}));
  select.addEventListener('change',()=>render(d.windows[Number(select.value)],Number(select.value)));
  render(d.windows[0],0);
  $('report').hidden=false;
  $('loading').hidden=true;
}).catch(()=>$('loading').textContent='The interval replay could not load evidence.json. The finding above is from this build. Serve the dist folder over HTTP rather than opening the file directly.');
