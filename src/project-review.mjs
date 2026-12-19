/** Read-only current versus incoming project values; consuming apps choose confirmation UI. */
import fs from 'node:fs';
import path from 'node:path';
import {spawn} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {handleCuraApi} from './cura-api.mjs';

export const projectReviewTools=[{name:'cura_project_review',description:'Read current Cura configuration and incoming staged native 3MF parameters side by side before deciding whether to import overrides. Reports values/formulas, source SHA-256 and support changes. Does not load a project, alter settings or decide approval policy for the application.',
 inputSchema:{type:'object',properties:{file_path:{type:'string'},offset:{type:'integer',minimum:0,default:0},limit:{type:'integer',minimum:1,maximum:300,default:300}},required:['file_path'],additionalProperties:false},
 annotations:{readOnlyHint:true,destructiveHint:false,openWorldHint:false}}];
export function stagedProject(filename,root){
 if(typeof filename!=='string'||!path.isAbsolute(filename)||path.extname(filename).toLowerCase()!=='.3mf')throw Error('Absolute staged .3mf path required');
 const file=fs.realpathSync(filename),base=fs.realpathSync(root),relative=path.relative(base,file);
 if(relative.startsWith('..')||path.isAbsolute(relative)||!fs.statSync(file).isFile())throw Error('Project must be a file under the staging folder');
 return file;
}
export function readProject(file){return new Promise((resolve,reject)=>{
 const helper=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../scripts/project_review.py');
 const child=spawn(process.env.CURA_MCP_PYTHON||(process.platform==='win32'?'python':'python3'),[helper],{windowsHide:true,stdio:['pipe','pipe','ignore']});let out='',settled=false;
 const done=(err,value)=>{if(settled)return;settled=true;clearTimeout(timer);err?reject(err):resolve(value);};
 const timer=setTimeout(()=>{child.kill();done(Error('Project review timed out'));},15000);
 child.on('error',err=>done(err));child.stdout.on('data',b=>{out+=b;if(out.length>1024*1024){child.kill();done(Error('Project review exceeds output limit'));}});
 child.on('close',code=>{try{const data=JSON.parse(out);if(code||data.error)done(Error(data.error||'Project review failed'));else done(null,data);}catch{done(Error('Invalid project review response'));}});
 child.stdin.on('error',()=>{});child.stdin.end(JSON.stringify({file_path:file}));
});}
function value(raw){
 if(typeof raw!=='string')return raw;
 if(raw==='True')return true;if(raw==='False')return false;
 try{return JSON.parse(raw);}catch{return raw;}
}
export function createProjectReviewHandler({read=readProject,cura=handleCuraApi,
 root=()=>process.env.CURA_MCP_PRINT_FILE_ROOT||path.resolve('print_files')}={}){
 return async function handle(name,args={}){
  if(name!=='cura_project_review'||Object.keys(args).some(k=>!['file_path','offset','limit'].includes(k)))throw Error('Expected only file_path and pagination for cura_project_review');
  const offset=args.offset??0,limit=args.limit??300;
  if(!Number.isInteger(offset)||offset<0||!Number.isInteger(limit)||limit<1||limit>300)throw Error('Invalid project review pagination');
  const filename=stagedProject(args.file_path,root()),incoming=await read(filename),before=await cura('cura_inspect',{});
  const configuration=await cura('cura_configuration',{});
  if(!configuration.revision)throw Error('Cura configuration revision unavailable; update the companion plugin');
  const changes=[];let count=0;
  for(const scope of incoming.scopes){
   const keys=Object.keys(scope.settings),current={};
   const available=scope.scope==='global'||before.extruders.some(e=>e.position===scope.extruder);
   if(available)for(let start=0;start<keys.length;start+=100){
    const result=await cura('cura_settings',{keys:keys.slice(start,start+100),...(scope.scope==='extruder'?{extruder:scope.extruder}:{})});
    Object.assign(current,result.settings);
   }
   for(const key of keys){
    const saved=scope.settings[key],old=current[key]?.value,proposed=value(saved.project_value);
    if(saved.expression||old===undefined||JSON.stringify(value(old))!==JSON.stringify(proposed)){
     count++;changes.push({scope:scope.scope,extruder:scope.extruder,key,
      current_value:old??null,incoming_value:proposed,incoming_is_expression:saved.expression,source:saved.source});
    }
   }
  }
  const after=await cura('cura_inspect',{}),afterConfiguration=await cura('cura_configuration',{});
  if(before.scene_revision!==after.scene_revision||configuration.revision!==afterConfiguration.revision)throw Error('Cura changed during comparison; review again before deciding');
  return {file_name:incoming.file_name,sha256:incoming.sha256,read_only:true,
   current_configuration:{machine:before.machine,quality:before.quality,extruders:before.extruders,revision:configuration.revision},
   incoming_configuration:incoming.scopes.map(({settings,...scope})=>scope),changes:changes.slice(offset,offset+limit),total_changes:count,
   offset,next_offset:offset+limit<count?offset+limit:null,truncated:offset+limit<count,
   choices:{open_as_project:'Apply the incoming native project settings after the application/user approves the review.',open_as_model:'Import geometry while retaining the current printer/profile settings.'},
   support_changes:changes.filter(c=>c.key==='support_enable'),
   note:incoming.note+' Formula values require human/application review; this endpoint does not execute them or imply import approval.'};
 };
}
export const handleProjectReview=createProjectReviewHandler();
