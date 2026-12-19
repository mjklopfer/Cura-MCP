/** Exact, one-use approvals for recognized printer prompts; no generic OK/ignore. */
import crypto from 'node:crypto';
import {invokeHelper} from './ultituner-api.mjs';
import {printerBaseUrl} from './printer-config.mjs';
import {executionApprovalFields,requireExecutionApproval,snapshotOption,readCuraApprovalContext} from './prompt-review.mjs';

const fields={prompt_id:{type:'string',pattern:'^[a-f0-9]{64}$'},
 bed_is_clear:{type:'boolean',description:'Human confirms the print and loose debris are physically removed.'},
 material_is_loaded:{type:'boolean',description:'Human confirms the displayed replacement material is physically loaded.'},
 loaded_material:{type:'string',minLength:1,maxLength:80,description:'Human-confirmed actual material type, e.g. PLA; may correct an inaccurate printer report.'},
 allow_material_type_mismatch:{type:'boolean',description:'Explicitly override a reported/required/actual material mismatch after showing it to the human. Does not adjust job temperatures or profiles.'}};
function tool(name,description,properties,required,readOnly){return {name,description,
 inputSchema:{type:'object',properties,required,additionalProperties:false},
 annotations:{readOnlyHint:readOnly,destructiveHint:!readOnly,openWorldHint:false}};}
export const printerPromptTools=[
 tool('printer_prompts','Read recognized cleanup/material-substitution prompts, their job identity, required human confirmation and blockers. No acknowledgement. Requires the existing private pinned SSH transport.',{},[],true),
 tool('confirm_printer_prompt','Prepare one five-minute approval for the exact prompt and job. Requires physical bed-clear or actual loaded-material confirmation. Show material mismatches explicitly; allow_material_type_mismatch=true permits the human override, including an incorrect printer report. Cleanup may release the next queued print.',fields,['prompt_id'],false),
 tool('printer_acknowledge_prompt','Execute only after explicit user approval of the reviewed action and offering a fresh bed snapshot. Rechecks job, native waiting step, warning identity and Cura review; refuses replacements/unrelated errors. Never clears all errors or retries automatically.',{...fields,...executionApprovalFields,confirmation_token:{type:'string'}},['prompt_id','confirmation_token','approval_confirmed','snapshot_choice'],false)
];
function valuesFor(args){
 const allowed=new Set([...Object.keys(fields),...Object.keys(executionApprovalFields),'confirmation_token']);
 if(Object.keys(args).some(k=>!allowed.has(k))||typeof args.prompt_id!=='string'||!/^[a-f0-9]{64}$/.test(args.prompt_id))throw Error('Exact prompt_id and recognized confirmation fields are required');
 const values={};
 for(const key of ['bed_is_clear','material_is_loaded','allow_material_type_mismatch'])if(args[key]!==undefined){if(typeof args[key]!=='boolean')throw Error(key+' must be boolean');values[key]=args[key];}
 if(args.loaded_material!==undefined){if(typeof args.loaded_material!=='string'||!args.loaded_material.trim()||args.loaded_material.length>80)throw Error('Invalid loaded_material');values.loaded_material=args.loaded_material;}
 return values;
}
export function createPrinterPromptHandler({invoke=invokeHelper,origin=printerBaseUrl,now=Date.now,readCura=readCuraApprovalContext}={}){
 const pending=new Map();
 return async function handle(name,args={}){
  const host=new URL(origin()).hostname;
  if(name==='printer_prompts'){
   if(Object.keys(args).length)throw Error('printer_prompts takes no arguments');
   const state=await invoke({operation:'inspect_prompts',host});
   return {...state,cura_configuration:await readCura(),snapshot_option:snapshotOption(),explicit_execution_approval_required:true};
  }
  if(!['confirm_printer_prompt','printer_acknowledge_prompt'].includes(name))throw Error('Unknown printer prompt tool');
  const values=valuesFor(args),canonical=JSON.stringify({host,prompt_id:args.prompt_id,values});
  for(const [key,p]of pending)if(p.expires<=now())pending.delete(key);
  if(name==='confirm_printer_prompt'){
   if(args.confirmation_token!==undefined||args.approval_confirmed!==undefined||args.snapshot_choice!==undefined)throw Error('Preparation is read-only; approval and snapshot choice belong to execution after review');
   const plan=await invoke({operation:'plan_prompt',host,prompt_id:args.prompt_id,values});
   if(plan.allowed!==true||typeof plan.fingerprint!=='string'||!/^[a-f0-9]{64}$/.test(plan.fingerprint))throw Error('Printer did not return a valid prompt plan');
   const cura_configuration=await readCura();
   const token=crypto.randomUUID();pending.set(token,{canonical,fingerprint:plan.fingerprint,cura:JSON.stringify(cura_configuration),expires:now()+300000});
   const {command,...review}=plan;
   return {...review,cura_configuration,snapshot_option:snapshotOption(),explicit_execution_approval_required:true,confirmation_token:token,expires_in_seconds:300};
  }
  const approved=pending.get(args.confirmation_token);pending.delete(args.confirmation_token);
  requireExecutionApproval(args);
  if(!approved||approved.expires<=now()||approved.canonical!==canonical)throw Error('Confirmation expired, reused or does not match the exact host/prompt/values');
  if(JSON.stringify(await readCura())!==approved.cura)throw Error('Cura configuration changed after review; inspect and obtain fresh approval');
  const result=await invoke({operation:'acknowledge_prompt',host,prompt_id:args.prompt_id,values,fingerprint:approved.fingerprint});
  return {...result,approval_confirmed:true,snapshot_choice:args.snapshot_choice};
 };
}
export const handlePrinterPrompt=createPrinterPromptHandler();
