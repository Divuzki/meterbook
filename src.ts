type Line = {line:string,workload:string,team:string,allocation:number};
const rules = document.querySelector<HTMLSelectElement>('#rule')!;
const money = (n:number) => new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'}).format(n/100);
async function report(rule:string):Promise<Line[]> {return (await fetch('/'+rule+'.json')).json()}
const baseline = await report('v1');
async function render(){
  const rows = await report(rules.value);
  const body = document.querySelector('tbody')!;
  body.replaceChildren();
  for(const row of rows){
    const prev=baseline.find(r=>r.line===row.line && r.team===row.team);
    const tr=body.insertRow();
    for(const value of [row.line,row.workload,row.team,money(row.allocation),money(row.allocation-(prev?.allocation??0))]) tr.insertCell().textContent=value;
  }
  document.querySelector('#total')!.textContent='Reconciled invoice total '+money(rows.reduce((n,r)=>n+r.allocation,0));
}
rules.onchange=render;
await render();

