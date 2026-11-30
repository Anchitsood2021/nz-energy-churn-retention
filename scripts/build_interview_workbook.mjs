// Author the reviewed workbook with the Codex bundled @oai/artifact-tool runtime.
// The portable Python pipeline consumes the canonical JSON and supplied XLSX;
// this optional authoring script requires that bundled runtime, not a new data platform.
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { Workbook, SpreadsheetFile, FileBlob } from '@oai/artifact-tool';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const outputDir = path.join(root, 'outputs/project3');
const previewDir = path.join(root, 'tmp/workbook-review');
await fs.mkdir(outputDir, {recursive:true});
await fs.mkdir(previewDir, {recursive:true});
const content = JSON.parse(await fs.readFile(path.join(root,'docs/interview_bank.json'),'utf8'));
const wb = Workbook.create();
const widths = {
  How_To_Use: [24,110],
  Questions: [10,26,24,16,12,58,104,52,48,52,58],
  Live_Coding: [12,18,26,64,110,64,54,54],
  Case_Scenarios: [10,28,62,114,68,60],
  STAR_Stories: [12,26,65,66,105,94,82,60],
  Sources: [10,66,110,115,18]
};
const col = n => String.fromCharCode(65+n);
for (const [name, raw] of Object.entries(content.sheets)) {
  const sheet = wb.worksheets.add(name);
  const matrix = raw.map(row => row.map(value => typeof value==='string' && value.startsWith('=') ? "'"+value : value));
  const last=col(matrix[0].length-1);
  const range=sheet.getRange(`A1:${last}${matrix.length}`);
  range.values=matrix;
  range.format.font={name:'Arial',size:11,color:'#243347'};
  range.format.wrapText=true;
  range.format.verticalAlignment='top';
  sheet.showGridLines=false;
  const table=sheet.tables.add(`A1:${last}${matrix.length}`,true,`${name.replaceAll('_','')}Table`);
  table.showFilterButton=true;
  const header=sheet.getRange(`A1:${last}1`);
  header.format.fill='#183153';
  header.format.font={name:'Arial',size:11,bold:true,color:'#FFFFFF'};
  header.format.rowHeight=45;
  header.format.verticalAlignment='center';
  header.format.horizontalAlignment='center';
  widths[name].forEach((width,i)=>sheet.getRange(`${col(i)}1:${col(i)}${matrix.length}`).format.columnWidth=width);
  for (let r=1;r<matrix.length;r++) {
    // Fit long study prose/code conservatively; Excel's maximum row height is 409 pt.
    const lines=matrix[r].map((value,c)=>String(value).split('\n').reduce((sum,s)=>sum+Math.max(1,Math.ceil(s.length/(widths[name][c]*0.88))),0));
    sheet.getRange(`A${r+1}:${last}${r+1}`).format.rowHeight=Math.min(390,Math.max(48,Math.max(...lines)*15+16));
    if(r%2===0) sheet.getRange(`A${r+1}:${last}${r+1}`).format.fill='#F1F5F8';
  }
  sheet.freezePanes.freezeRows(1);
  sheet.freezePanes.freezeColumns(1);
  if(name==='How_To_Use') sheet.tabColor='#183153';
}
wb.recalculate();
console.log((await wb.inspect({kind:'sheet,table',maxChars:2300,tableMaxRows:1,tableMaxCols:3})).ndjson);
console.log((await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20},maxChars:1500})).ndjson);
const output=path.join(outputDir,'Project_3_Interview_Bank.xlsx');
await (await SpreadsheetFile.exportXlsx(wb)).save(output);
// Re-open the saved file through the public API and render every sheet.
const readback=await SpreadsheetFile.importXlsx(await FileBlob.load(output));
console.log((await readback.inspect({kind:'sheet',include:'id,name',maxChars:2000})).ndjson);
const ranges={How_To_Use:'A1:B4',Questions:'F1:G3',Live_Coding:'D1:F3',Case_Scenarios:'B1:D3',STAR_Stories:'C1:F2',Sources:'B1:D3'};
for(const [sheetName,range] of Object.entries(ranges)) {
  const preview=await readback.render({sheetName,range,scale:1,format:'png'});
  await fs.writeFile(path.join(previewDir,`${sheetName}.png`),new Uint8Array(await preview.arrayBuffer()));
}
console.log('Exported and reopened six-sheet workbook; rendered all six tabs.');
