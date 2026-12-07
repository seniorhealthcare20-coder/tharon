from pathlib import Path
path=Path("site/app.js")
source=path.read_text()
helpers="""function buildingMoveDay(l){
 if(!window.TLReferral.date(l.moveIn)||l.moveInDateUnconfirmed||l.stage==='lost')return '';
 if(l.stage==='movein')return l.moveIn<=TL.T?l.moveIn:'';
 return TL.simpleSummary(l).scheduled?l.moveIn:'';
}
function buildingMoveLabel(l){
 if(l.stage==='lost')return '';
 const day=buildingMoveDay(l);
 const formatted=day?new Date(day+'T12:00:00Z').toLocaleDateString('en-US',{month:'short',day:'numeric',year:'numeric',timeZone:'UTC'}):'';
 const label=l.stage==='movein'?(day?'Moved in '+formatted:'Move-in date unconfirmed'):(day?'Scheduled move-in '+formatted:'Move-in not scheduled');
 return `<small class="block">${label}</small>`;
}
function byBuildingMoveDate(leads){
 return [...leads].sort((a,b)=>{
  const left=buildingMoveDay(a),right=buildingMoveDay(b);
  if(!left||!right)return Number(Boolean(right))-Number(Boolean(left));
  return a.stage==='movein'?right.localeCompare(left):left.localeCompare(right);
 });
}
"""
for old,new in [
 ("function buildingProfileGroups(leads){",helpers+"function buildingProfileGroups(leads){"),
 ("items.map(row)","byBuildingMoveDate(items).map(row)"),
 ("</a> ${stageChip(l.stage)} <small>","</a> ${stageChip(l.stage)}${buildingMoveLabel(l)} <small>"),
 ("${leads.map(leadCard).join('')}","${byBuildingMoveDate(leads).map(leadCard).join('')}"),
 ("${unassigned.map(leadCard).join('')}","${byBuildingMoveDate(unassigned).map(leadCard).join('')}"),
 ("${leadAgingText(l)}<small>","${buildingMoveLabel(l)}${leadAgingText(l)}<small>")]:
 if source.count(old)!=1: raise ValueError(old)
 source=source.replace(old,new)
path.write_text(source)
