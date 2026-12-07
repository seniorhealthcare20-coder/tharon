from pathlib import Path

path = Path("site/app.js")
source = path.read_text()
changes = [
    ("view==='moved'?l.stage==='movein':view==='lost'?",
     "view==='movements'?(l.stage==='movein'||(TL.isOpen(l)&&TL.simpleSummary(l).scheduled)):view==='moved'?l.stage==='movein':view==='lost'?"),
    ("['upcoming','Upcoming move-ins'],...(view", "['movements','Movements'],['upcoming','Upcoming move-ins'],...(view"),
    ("<p>Newest added first ·", "<p>${view==='movements'?(UI.movementOrder==='newest'?'Newest move-in first':'Oldest move-in first'):'Newest added first'} ·"),
    (" const head=`<section class=\"hello\"><h2>${view==='overdue-movein'",
     """ const movementView=view==='movements';
 const head=`<section class="hello"><h2>${movementView?'Movements':view==='overdue-movein'"""),
    ('<label>Search<input id="fq"', '''${movementView?`<label>Move-in date<select class="input" data-change="movementOrder">${opt([['oldest','Oldest to newest'],['newest','Newest to oldest']],UI.movementOrder||'oldest')}</select></label>`:''}<label>Search<input id="fq"'''),
    ('<div class="seg" aria-label="Display">', '''${movementView?'':`<div class="seg" aria-label="Display">'''),
    ('By building</button></div></div>`;', '''By building</button></div>`}</div>`;'''),
    (" if(UI.view==='buildings'){const groups=", " if(!movementView&&UI.view==='buildings'){const groups="),
    ('simple-referral-list">${ls.map(leadCard)', '''simple-referral-list">${(movementView?sortMarketerMovements(ls,UI.movementOrder):ls).map(leadCard)'''),
    ("function buildingProfileGroups(leads){", """function sortMarketerMovements(leads,order){
 const rows=leads.map(lead=>({lead,date:buildingMoveDay(lead)}));
 rows.sort((a,b)=>{
  if(!a.date||!b.date)return Number(Boolean(b.date))-Number(Boolean(a.date));
  return order==='newest'?b.date.localeCompare(a.date):a.date.localeCompare(b.date);
 });
 return rows.map(row=>row.lead);
}
function buildingProfileGroups(leads){"""),
    ("if(a==='simpleView'){UI.view='buildings';UI.leadMaker='all';", """if(a==='simpleView'){UI.view='buildings';
   if(el.dataset.marketer){UI.leadMaker=el.dataset.marketer;UI.movementOrder='oldest';}
   else if(!el.closest('[aria-label="Referral views"]'))UI.leadMaker='all';
   """),
    ("  if(c==='closedOutcome')", "  if(c==='movementOrder'){UI.movementOrder=el.value==='newest'?'newest':'oldest';return render();}\n  if(c==='closedOutcome')"),
    ("${m.closedLost?\u0060<p", """<button class="btn small ghost" data-act="simpleView" data-view="movements" data-marketer="${esc(m.id)}">View movements</button>${m.closedLost?`<p"""),
]
for old, new in changes:
    if source.count(old) != 1:
        raise ValueError(old)
    source = source.replace(old, new)
path.write_text(source)
