import crypto from 'node:crypto';
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import {invokeHelper} from './ultituner-api.mjs';
import {printerBaseUrl} from './printer-config.mjs';
import {executionApprovalFields, requireExecutionApproval, snapshotOption, readCuraApprovalContext} from './prompt-review.mjs';

const index = {type:'number', minimum:-20, maximum:20, multipleOf:0.5,
  description:'Signed reference sheet line number, not millimeters.'};
const readings = {x:index,y:index};
const yes = {type:'boolean',const:true};
const actions = {
  start: 'Heat and move the printer, temporarily zero offsets and print lines on clear glass. No sheet in printer.',
  removed: 'Confirm the cooled glass was removed with pattern attached.',
  on_sheet: 'Confirm glass placed on reference sheet outside printer.',
  apply: 'Save approved X and Y readings through the native wizard. If already at Y, require matching saved X and send Y only.',
  finish: 'Confirm both saved values and clean glass secured back in printer before closing wizard.',
  abort: 'Request native wizard abort. Restoration depends on the current step. Check saved and active values afterward.'
};
const fields = {action:{type:'string',enum:Object.keys(actions)},...readings,bed_is_clear:yes,
  both_materials_loaded:yes,glass_removed:yes,glass_on_sheet:yes,clean_glass_installed:yes};
const tool=(name,description,properties,required,readOnlyHint)=>({name,description,
  inputSchema:{type:'object',properties,required,additionalProperties:false},
  annotations:{readOnlyHint,destructiveHint:!readOnlyHint,openWorldHint:false}});
export const xyTools=[
  tool('printer_xy_calibration_status','Read native S5 XY stage, notice and ordered core pair offsets. Supply both expected sheet readings for live and saved verification. Optional bounded wait for step change.',
    {...readings,wait_seconds:{type:'integer',minimum:0,maximum:30}},[],true),
  tool('confirm_xy_calibration','Read-only review of one exact action. Start requires clear bed and both materials loaded. Removed and on_sheet require physical confirmation. Apply/finish require both signed readings. Finish also requires clean glass installed. Offer snapshot and get explicit approval after review.',
    fields,['action'],true),
  tool('printer_xy_calibration_execute','Execute only the reviewed action after explicit approval. Never automatically retry. Read status for next step.',
    {...fields,...executionApprovalFields,confirmation_token:{type:'string'}},
    ['action','confirmation_token','approval_confirmed','snapshot_choice'],false)
];

async function archive(host,state,write){
  const key=crypto.createHash('sha256').update(JSON.stringify([host,state.identity])).digest('hex');
  const folder=path.join(os.homedir(),'.cura-mcp','xy');
  const file=path.join(folder,key+'.json');
  if(write){
    await fs.mkdir(folder,{recursive:true,mode:0o700});
    const temp=file+'.'+crypto.randomUUID();
    await fs.writeFile(temp,JSON.stringify({recorded_at:new Date().toISOString(),indexes:state.indexes,
      active_mm:state.active_mm,stored_mm:state.stored_mm}),{mode:0o600,flag:'wx'});
    await fs.rename(temp,file);
  }
  try{return JSON.parse(await fs.readFile(file,'utf8'));}
  catch(error){if(error.code==='ENOENT')return null;throw error;}
}

export function createXYHandler({invoke=invokeHelper,origin=printerBaseUrl,now=Date.now,
  cura=readCuraApprovalContext,record=archive}={}){
  const pending=new Map();
  return async function handle(name,args={}){
    const spec=xyTools.find(t=>t.name===name)?.inputSchema;
    if(!spec || Object.keys(args).some(k=>!Object.hasOwn(spec.properties,k)) ||
       spec.required.some(k=>!Object.hasOwn(args,k)))throw Error('Invalid XY tool fields');
    const host=new URL(origin()).hostname;
    const {confirmation_token,approval_confirmed,snapshot_choice,wait_seconds=0,...raw}=args;
    const values=Object.fromEntries(Object.entries(raw).sort());
    if(('x' in values || 'y' in values) && ![values.x,values.y].every(v=>Number.isFinite(v)&&Math.abs(v)<=20&&Number.isInteger(2*v)))
      throw Error('Provide both signed XY line numbers from -20 to 20 in half steps');
    if(name==='printer_xy_calibration_status'){
      if(!Number.isInteger(wait_seconds)||wait_seconds<0||wait_seconds>30)throw Error('Invalid wait');
      const read=()=>invoke({operation:'xy_status',host,values});
      const end=now()+wait_seconds*1000;
      let result=await read();
      const initial=result.state.step;
      while(initial && !['REMOVE_GLASS_PLATE','PLACE_PLATE_ON_SHEET','X_OFFSET','Y_OFFSET','XY_OFFSET_CALIBRATED'].includes(initial)
          && !result.state.blockers.length && result.state.step===initial && now()+4000<end){
        await new Promise(resolve=>setTimeout(resolve,3000));
        result=await read();
      }
      return {...result,operator_notification:result.state.step ? result.state.notice : null,
        last_start_baseline:await record(host,result.state,false),snapshot_option:snapshotOption()};
    }
    if(!Object.hasOwn(actions,values.action))throw Error('Unknown action');
    const canonical=JSON.stringify({host,values});
    for(const [key,p] of pending)if(p.expires<=now())pending.delete(key);
    if(name==='confirm_xy_calibration'){
      const plan=await invoke({operation:'xy_plan',host,values});
      if(!plan.state?.identity || !/^[a-f0-9]{64}$/.test(plan.fingerprint))throw Error('Invalid XY plan');
      const config=await cura();
      const token=crypto.randomUUID();
      pending.set(token,{canonical,plan,config:JSON.stringify(config),expires:now()+300000});
      return {...plan,values,effect:actions[values.action],cura_configuration:config,
        last_start_baseline:await record(host,plan.state,false),snapshot_option:snapshotOption(),
        confirmation_token:token,expires_in_seconds:300,explicit_approval_required:true};
    }
    const ticket=pending.get(confirmation_token);
    pending.delete(confirmation_token);
    requireExecutionApproval({approval_confirmed,snapshot_choice});
    if(!ticket || ticket.canonical!==canonical || ticket.config!==JSON.stringify(await cura()) || now()>=ticket.expires)
      throw Error('Expired, changed or used XY review. Inspect again.');
    if(values.action==='start')await record(host,ticket.plan.state,true);
    const result=await invoke({operation:'xy_execute',host,values,fingerprint:ticket.plan.fingerprint});
    return {...result,operator_notification:result.state.notice,approval_confirmed,snapshot_choice};
  };
}
export const handleXY=createXYHandler();
