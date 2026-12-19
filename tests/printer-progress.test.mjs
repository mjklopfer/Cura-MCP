import test from 'node:test';
import assert from 'node:assert/strict';
import {createPrinterProgressHandler,printerProgressTools} from '../src/printer-progress.mjs';

test('native progress tool is read-only and dispatches only the fixed inspection',async()=>{
 const calls=[];const h=createPrinterProgressHandler({origin:()=> 'http://printer.invalid',invoke:async args=>{calls.push(args);return {layer_nr:12,layer_total:537,cura_preview_layer:12};}});
 assert.equal(printerProgressTools[0].annotations.readOnlyHint,true);
 assert.equal((await h('printer_progress_details')).cura_preview_layer,12);
 assert.deepEqual(calls,[{operation:'inspect_progress',host:'printer.invalid'}]);
 await assert.rejects(()=>h('printer_progress_details',{action:'clear_bed'}));
 assert.equal(calls.length,1);
});

test('unavailable native progress never claims that the printer failed or fabricates a layer',async()=>{
 const h=createPrinterProgressHandler({origin:()=> 'http://printer.invalid',now:()=> 'checked-now',invoke:async()=>{throw Error('transport details must remain private');}});
 const r=await h('printer_progress_details');
 assert.equal(r.available,false);assert.equal(r.cura_preview_layer,null);assert.equal(r.checked_at,'checked-now');
 assert.doesNotMatch(JSON.stringify(r),/transport details/);
});
