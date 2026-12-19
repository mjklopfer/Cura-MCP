/** Read native layer markers via the existing authenticated, pinned SSH helper. */
import {invokeHelper} from './ultituner-api.mjs';
import {printerBaseUrl} from './printer-config.mjs';
export const printerProgressTools=[{
 name:'printer_progress_details',
 description:'Read native S5 PRINT layer_nr/layer_total/first_layer, timing, job identity and reported XYZ via existing pinned SSH. Returns cura_preview_layer for verified zero-based jobs. No motion, firmware changes, MQTT subscription or acknowledgements. Values track parsed/queued G-code, not guaranteed physical execution. Requires optional private SSH transport; unavailable reads are not print failures.',
 inputSchema:{type:'object',properties:{},additionalProperties:false},
 annotations:{readOnlyHint:true,destructiveHint:false,openWorldHint:false}
}];
export function createPrinterProgressHandler({invoke=invokeHelper,origin=printerBaseUrl,now=()=>new Date().toISOString()}={}){
 return async function handle(name,args={}){
  if(name!=='printer_progress_details'||!args||typeof args!=='object'||Array.isArray(args)||Object.keys(args).length)throw Error('printer_progress_details takes no arguments');
  const host=new URL(origin()).hostname;
  try{return await invoke({operation:'inspect_progress',host});}
  catch{return {checked_at:now(),available:false,layer_values_available:false,cura_preview_layer:null,read_only:true,
   reason:'Extended progress could not be read; check the existing pinned SSH transport and native metadata availability. No printer failure is inferred.'};}
 };
}
export const handlePrinterProgress=createPrinterProgressHandler();
