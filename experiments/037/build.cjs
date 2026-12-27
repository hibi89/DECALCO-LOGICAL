const fs=require('fs'), {rows}=require('./paths.cjs'),{X,cases}=require('./explore.json')
const html=fs.readFileSync('viewer.tpl','utf8').replace('__ROWS__',JSON.stringify(rows.map(x=>x[0]))).replace('__CLS__',JSON.stringify(X.map(x=>x[0]).join('')))
fs.writeFileSync('replay.html',html)
const el={},document={getElementById:id=>el[id]??={getContext:()=>({clearRect(){},fillRect(){},beginPath(){},stroke(){},moveTo(){},lineTo(){},arc(){},fill(){}})}}
eval(html.split('<script>')[1].split('</script>')[0]+';for(let [x,y,z] of cases)if(x>=10&&x<=30&&y>=10&&y<=30&&update(x,y)!==z)throw Error([x,y,z])')
console.log('441 checked')
