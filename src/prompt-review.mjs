/** Read-only approval context shared by both printer acknowledgement paths. */
import {handleCuraApi} from './cura-api.mjs';

export const executionApprovalFields={
 approval_confirmed:{type:'boolean',const:true,description:'Explicit user approval of this exact reviewed action. Never infer from a token or a general request to implement controls.'},
 snapshot_choice:{type:'string',enum:['viewed','declined','unavailable'],description:'Offer a fresh printer-bed snapshot before approval. Record whether the user viewed it, declined it, or it was unavailable. A snapshot cannot prove bed clearance or material identity.'}
};
export function requireExecutionApproval(args){
 if(args.approval_confirmed!==true)throw Error('Explicit approval_confirmed=true is required before executing this acknowledgement');
 if(!['viewed','declined','unavailable'].includes(args.snapshot_choice))throw Error('Offer a current bed snapshot and record snapshot_choice before executing');
}
export function snapshotOption(){return {
 offered:true,tool:'printer_camera_snapshot',arguments:{camera_index:0},
 alternate_tool:'printer_camera_snapshots',alternate_arguments:{camera_indices:[0,1]},
 instruction:'Offer a fresh image of the actual printer bed before approval; this is not cura_snapshot (the model preview). A missing camera never means the bed is clear.',
 required_for_approval:false
};}
export async function readCuraApprovalContext(cura=handleCuraApi){
 try{
  const config=await cura('cura_configuration',{});
  if(!config.revision||!Array.isArray(config.current?.extruders))throw Error('Incomplete configuration');
  return {available:true,revision:config.revision,printer:config.current.printer,
   extruders:config.current.extruders.map(e=>({position:Number(e.position)+1,core:e.core,configured_material:e.material,material_id:e.material_id})),
   meaning:'Cura configuration, not proof of physical filament. Positions are printer-facing 1/2; do not infer left/right or color.'};
 }catch{return {available:false,warning:'Cura material configuration could not be read. Tell the user it is unavailable; do not infer the loaded material.'};}
}
