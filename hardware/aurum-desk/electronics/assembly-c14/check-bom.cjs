const fs=require('fs'),html=fs.readFileSync('Aurum-A1-BOM.html','utf8').replaceAll('\r',''), assert=require('node:assert');
class Cell{click(){}setAttribute(){}constructor(){this.classList={toggle(){}}}append(){}prepend(){}replaceChildren(){}insertRow(){return new Cell}insertCell(){let c=new Cell;c.parentNode=this;return c}set id(v){doc[v]=this}}
let doc={data:{textContent:html.split('text/plain">')[1].split('</script>')[0]}},document={getElementById:id=>doc[id]??=new Cell,createElement:()=>new Cell,querySelector:()=>new Cell},localStorage={getItem:()=>null};
for(let [id,v] of Object.entries({power:"ETA",port:"Rear",bat:"36",rf:"A",qty:1,find:""}))document.getElementById(id).value=v;
document.getElementById("reuse").checked=true;
eval(html.split('<script>')[1].split('</script>')[0]+ String.raw`
for(const housing of ["C1.9","C1.8","C1.7"])for(const mode of ["NTC","NONE","USB"])for(const seat of ["YX"])for(const port of ["Rear","Side"]){
 el('housing').value=housing;el('charge').value=mode;el('seat').value=seat;el('port').value=port;draw();
 const fit=fs.readFileSync("assembly-c14/"+port+"/Desk-C1.4-ETA/assembly.csv","utf8").trim().split(/\r?\n/).slice(1).map(x=>x.split(",")).filter(x=>x[port==="Rear"?3:4]==="FIT").map(x=>x[0])
 const refs=subset().filter(r=>+r[5]&&!/^(EP1|BT1|PAD1|PAD2|WIRE1|FIX1|CASE1|M1|INS1|NUT1|PCB1)$/.test(key(r))).flatMap(r=>{assert.equal(+r[5],r[1].split(" ").length);return r[1].split(" ")})
 const bulk=subset().find(r=>key(r)==="C17")
 assert.equal(bulk[1],"C17 C18 C19 C21 C22")
 assert.equal(bulk[2],"CL10A106MA8NRNC")
 assert.equal(+bulk[5],5)
 assert.equal(quote(bulk)[2],0)
 assert.equal(subset().find(r=>key(r)==="C4")[1],"C4")
 const kits=subset().filter(r=>["INS1","NUT1"].includes(key(r)))
 assert.equal(kits.length,1)
 assert.equal(key(kits[0]),housing!=="C1.7"?"NUT1":"INS1")
 assert.equal(+kits[0][5],2)
 if(housing!=="C1.7")assert.ok(channel(kits[0])[1].includes("taobao.com"))
 for(const [id,size,cost] of (housing!=="C1.7"?[['M1',100,3.75],['NUT1',50,2.45]]:[['M1',100,3.75],['INS1',20,1.5]])){
   const r=subset().find(x=>key(x)===id)
   assert.equal(+r[5],2)
   assert.equal(purchase(r,size,0)[1],cost)
   assert.equal(purchase(r,size+1,0)[1],2*cost)
 }
 for(const [id,price] of Object.entries({PAD1:2.30,WIRE1:4.90,PAD2:5,FIX1:3.90})){
   const r=subset().find(x=>key(x)===id)
   const included=id==="PAD2"||(id==="FIX1"?mode!=="USB":mode==="NTC")
   assert.equal(!!r,included)
   if(!r)continue
   assert.match(channel(r)[1],/skuId=\d+/)
   assert.equal(purchase(r,5,0)[1],price)
 }
 for(const [ref,mpn,id,qty,price] of [["D5","PESD5V0S1BA,115","580850337036",5,2.31],["U5","USBLC6-2SC6","522577364943",1,0.67]]){
   const r=subset().find(r=>key(r)===ref)
   assert.ok(r[2].endsWith(mpn))
   assert.equal(quote(r)[2],1)
   assert.equal(channel(r)[1],"https://item.taobao.com/item.htm?id="+id)
   assert.equal(purchase(r,qty,0)[1],price)
   assert.equal(purchase(r,qty+1,0)[1],price*2)
 }
 assert.equal(purchase(subset().find(r=>key(r)==="L1"),1,0)[1],0.33)
 const omit=mode==="NONE"?["RT1","U3","R3","R4","R5","R8"]:mode==="USB"?["RT1","J2"]:[]
 assert.deepEqual(refs.sort(),fit.filter(r=>!omit.includes(r)).concat(mode==="NONE"?["R37"]:[]).sort())
 assert.equal(subset().some(r=>key(r)==="BT1"),mode!=="USB")
 assert.equal(subset().find(r=>key(r)==="J1")[11]==="YX",seat==="YX")
 el("download").onclick();console.log("PASS",housing,port,seat,mode,refs.length)
}
`)
