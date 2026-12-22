const fs=require('fs'),html=fs.readFileSync('Aurum-A1-BOM.html','utf8').replaceAll('\r',''), assert=require('node:assert');
class Cell{click(){}setAttribute(){}constructor(){this.classList={toggle(){}}}append(){}prepend(){}replaceChildren(){}insertRow(){return new Cell}insertCell(){let c=new Cell;c.parentNode=this;return c}set id(v){doc[v]=this}}
let doc={data:{textContent:html.split('text/plain">')[1].split('</script>')[0]}},document={getElementById:id=>doc[id]??=new Cell,createElement:()=>new Cell,querySelector:()=>new Cell},localStorage={getItem:()=>null};
for(let [id,v] of Object.entries({power:"ETA",port:"Rear",bat:"36",rf:"A",qty:1,find:""}))document.getElementById(id).value=v;
document.getElementById("reuse").checked=true;
eval(html.split('<script>')[1].split('</script>')[0]+ String.raw`
for(const mode of ["NTC","NONE","USB"])for(const seat of ["SH","YX"])for(const port of ["Rear","Side"]){
 el('charge').value=mode;el('seat').value=seat;el('cap25').checked=true;el('port').value=port;draw();
 const fit=fs.readFileSync("assembly-c13/"+port+"/Desk-C1.3-ETA/assembly.csv","utf8").trim().split(/\r?\n/).slice(1).map(x=>x.split(",")).filter(x=>x[port==="Rear"?3:4]==="FIT").map(x=>x[0])
 const refs=subset().filter(r=>+r[5]&&!/^(EP1|BT1|PAD1|PAD2|CASE1|M1|PCB1)$/.test(key(r))).flatMap(r=>{assert.equal(+r[5],r[1].split(" ").length);return r[1].split(" ")})
 const omit=mode==="NONE"?["RT1","U3","R3","R4","R5","R8"]:mode==="USB"?["RT1","J2"]:[]
 assert.deepEqual(refs.sort(),fit.filter(r=>!omit.includes(r)).concat(mode==="NONE"?["R37"]:[]).sort())
 assert.equal(subset().some(r=>key(r)==="BT1"),mode!=="USB")
 assert.equal(subset().find(r=>key(r)==="J1")[11]==="YX",seat==="YX")
 el("download").onclick();console.log("PASS",port,seat,mode,refs.length)
}
`)
