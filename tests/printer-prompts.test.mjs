import test from 'node:test';
import assert from 'node:assert/strict';
import {createPrinterPromptHandler,printerPromptTools} from '../src/printer-prompts.mjs';
import {readCuraApprovalContext} from '../src/prompt-review.mjs';

const id='a'.repeat(64),fp='b'.repeat(64);
const approval={approval_confirmed:true,snapshot_choice:'declined'};
const readCura=async()=>({available:true,revision:'stable',extruders:[]});
test('prompt inventory is read-only and only inspection reaches the helper',async()=>{
 const calls=[];const handle=createPrinterPromptHandler({readCura,origin:()=> 'http://printer.invalid',invoke:async x=>{calls.push(x);return {prompts:[]};}});
 assert.equal(printerPromptTools.length,3);assert.equal(printerPromptTools[0].annotations.readOnlyHint,true);
 const review=await handle('printer_prompts');assert.deepEqual(review.prompts,[]);assert.equal(review.snapshot_option.tool,'printer_camera_snapshot');assert.equal(review.cura_configuration.revision,'stable');assert.deepEqual(calls,[{operation:'inspect_prompts',host:'printer.invalid'}]);
 await assert.rejects(()=>handle('printer_prompts',{acknowledge:true}));
});
test('exact host, prompt, values and explicit mismatch override bind the one-use approval',async()=>{
 const calls=[];let host='printer.invalid';const handle=createPrinterPromptHandler({readCura,origin:()=> 'http://'+host,invoke:async x=>{calls.push(x);return x.operation==='plan_prompt'?{allowed:true,fingerprint:fp,prompt:{kind:'material_substitution'},command:{internal:true}}:{acknowledged:true};}});
 const values={prompt_id:id,material_is_loaded:true,loaded_material:'PLA',allow_material_type_mismatch:true};
 let plan=await handle('confirm_printer_prompt',values);assert.equal(plan.command,undefined);
 await assert.rejects(()=>handle('printer_acknowledge_prompt',{...approval,...values,allow_material_type_mismatch:false,confirmation_token:plan.confirmation_token}),/does not match/);
 assert.equal(calls.length,1);
 plan=await handle('confirm_printer_prompt',values);host='other.invalid';
 await assert.rejects(()=>handle('printer_acknowledge_prompt',{...approval,...values,confirmation_token:plan.confirmation_token}),/does not match/);
 host='printer.invalid';plan=await handle('confirm_printer_prompt',values);
 assert.equal((await handle('printer_acknowledge_prompt',{...approval,...values,confirmation_token:plan.confirmation_token})).acknowledged,true);
 assert.equal(calls.at(-1).fingerprint,fp);assert.equal(calls.at(-1).operation,'acknowledge_prompt');
 await assert.rejects(()=>handle('printer_acknowledge_prompt',{...approval,...values,confirmation_token:plan.confirmation_token}),/reused/);
});
test('expired and malformed approvals never send acknowledgement',async()=>{
 let now=0;const calls=[];const h=createPrinterPromptHandler({readCura,origin:()=> 'http://printer.invalid',now:()=>now,invoke:async x=>{calls.push(x);return {allowed:true,fingerprint:fp};}});
 const plan=await h('confirm_printer_prompt',{prompt_id:id,bed_is_clear:true});now=300000;
 await assert.rejects(()=>h('printer_acknowledge_prompt',{...approval,prompt_id:id,bed_is_clear:true,confirmation_token:plan.confirmation_token}),/expired/);
 for(const args of [{prompt_id:'bad'},{prompt_id:id,command:'shell'},{prompt_id:id,bed_is_clear:1},{prompt_id:id,loaded_material:''},{prompt_id:id,allow_material_type_mismatch:'true'}])await assert.rejects(()=>h('confirm_printer_prompt',args));
 assert.equal(calls.length,1);
});
test('invalid helper plans cannot issue tokens and unavailable prompts are not auto retried',async()=>{
 const h=createPrinterPromptHandler({readCura,origin:()=> 'http://printer.invalid',invoke:async()=>({allowed:false})});
 await assert.rejects(()=>h('confirm_printer_prompt',{prompt_id:id,bed_is_clear:true}),/valid prompt plan/);
});

test('both prompt kinds require explicit approval and snapshot choice; token alone cannot write',async()=>{
 for(const kind of ['bed_clear','material_substitution']){
  const calls=[];const h=createPrinterPromptHandler({readCura,origin:()=> 'http://printer.invalid',invoke:async x=>{
   calls.push(x);return {allowed:true,fingerprint:fp,prompt:{kind}};
  }});
  const values=kind==='bed_clear'?{prompt_id:id,bed_is_clear:true}:{prompt_id:id,material_is_loaded:true,loaded_material:'PLA'};
  for(const flags of [{},{approval_confirmed:false,snapshot_choice:'viewed'},{approval_confirmed:true},{approval_confirmed:true,snapshot_choice:'assumed'}]){
   const plan=await h('confirm_printer_prompt',values);
   assert.equal(plan.snapshot_option.offered,true);
   await assert.rejects(()=>h('printer_acknowledge_prompt',{...values,...flags,confirmation_token:plan.confirmation_token}),/approval|snapshot/);
  }
  assert.ok(calls.every(c=>c.operation==='plan_prompt'));
 }
});

test('Cura changes invalidate material review before any printer write',async()=>{
 let revision='old';const calls=[];
 const h=createPrinterPromptHandler({readCura:async()=>({available:true,revision}),origin:()=> 'http://printer.invalid',invoke:async x=>{calls.push(x);return {allowed:true,fingerprint:fp};}});
 const values={prompt_id:id,material_is_loaded:true,loaded_material:'PLA'};
 const plan=await h('confirm_printer_prompt',values);revision='new';
 await assert.rejects(()=>h('printer_acknowledge_prompt',{...values,...approval,confirmation_token:plan.confirmation_token}),/Cura configuration changed/);
 assert.equal(calls.length,1);
});

test('Cura material readback maps positions and marks unavailable configuration explicitly',async()=>{
 const context=await readCuraApprovalContext(async()=>({revision:'rev',current:{printer:{name:'S5'},extruders:[{position:0,core:'AA 0.4',material:'Red PLA'},{position:1,core:'AA 0.4',material:'Green PLA'}]}}));
 assert.deepEqual(context.extruders.map(e=>[e.position,e.configured_material]),[[1,'Red PLA'],[2,'Green PLA']]);
 assert.match(context.meaning,/not proof/);
 assert.equal((await readCuraApprovalContext(async()=>{throw Error('offline');})).available,false);
});
