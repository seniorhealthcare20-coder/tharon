from pathlib import Path

path = Path("site/app.js")
source = path.read_text()
changes = [
    ("view==='movements'?(l.stage==='movein'||(TL.isOpen(l)&&TL.simpleSummary(l).scheduled)):", ""),
    ("['movements','Movements'],", ""),
    (" const movementView=view==='movements';", " const dateSort=['oldest','newest'].includes(UI.movementOrder);"),
    ("movementView?'Movements':", ""),
    ("view==='movements'?(UI.movementOrder", "dateSort?(UI.movementOrder"),
    ('${movementView?`<label>Move-in date', '<label>Sort by move-in date'),
    ("opt([['oldest','Oldest to newest'],['newest','Newest to oldest']],UI.movementOrder||'oldest')",
     "opt([['added','Newest added'],['oldest','Oldest to newest'],['newest','Newest to oldest']],UI.movementOrder||'added')"),
    ("</select></label>`:''}<label>Search", "</select></label><label>Search"),
    ('${movementView?\'\':`<div class="seg" aria-label="Display">', '<div class="seg" aria-label="Display">'),
    ("By building</button></div>`}</div>`;", "By building</button></div></div>`;"),
    ("if(!movementView&&UI.view==='buildings')", "if(UI.view==='buildings')"),
    ("byBuildingMoveDate(leads).map(leadCard)", "(dateSort?sortMarketerMovements(leads,UI.movementOrder):byBuildingMoveDate(leads)).map(leadCard)"),
    ("byBuildingMoveDate(unassigned).map(leadCard)", "(dateSort?sortMarketerMovements(unassigned,UI.movementOrder):byBuildingMoveDate(unassigned)).map(leadCard)"),
    ("movementView?sortMarketerMovements", "dateSort?sortMarketerMovements"),
    ("data-view=\"movements\"", "data-view=\"moved\""),
    (">View movements</button>", ">View move-ins</button>"),
    ("if(c==='movementOrder'){UI.movementOrder=el.value==='newest'?'newest':'oldest';return render();}",
     "if(c==='movementOrder'){UI.movementOrder=['oldest','newest'].includes(el.value)?el.value:'added';UI.view='list';return render();}"),
]
for old, new in changes:
    if source.count(old) != 1:
        raise ValueError(old)
    source = source.replace(old, new)
path.write_text(source)
