import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {createProjectReviewHandler,stagedProject,projectReviewTools} from '../src/project-review.mjs';

test('review reports current versus incoming settings and never requests a write',async t=>{
 const folder=fs.mkdtempSync(path.join(os.tmpdir(),'project-review-'));t.after(()=>fs.rmSync(folder,{recursive:true,force:true}));
 const file=path.join(folder,'sample.3mf');fs.writeFileSync(file,'fixture');const calls=[];
 const handle=createProjectReviewHandler({root:()=>folder,read:async()=>({file_name:'sample.3mf',sha256:'fixture',note:'not evaluated',scopes:[{scope:'global',extruder:null,settings:{support_enable:{project_value:'True',expression:false,source:'source'},layer_height:{project_value:'0.1',expression:false},top_layers:{project_value:'=formula',expression:true}}}]}),cura:async(name,args)=>{
  calls.push(name);if(name==='cura_configuration')return {revision:'same'};
  if(name==='cura_inspect')return {scene_revision:'same',machine:{id:'fixture'},extruders:[]};
  if(name==='cura_settings')return {settings:{support_enable:{value:false},layer_height:{value:0.1},top_layers:{value:8}}};
  throw Error('Unexpected mutation');
 }});
 const result=await handle('cura_project_review',{file_path:file});assert.equal(projectReviewTools[0].annotations.readOnlyHint,true);
 assert.deepEqual(result.support_changes[0],{scope:'global',extruder:null,key:'support_enable',current_value:false,incoming_value:true,incoming_is_expression:false,source:'source'});
 assert.equal(result.total_changes,2);assert.equal(result.changes[1].incoming_is_expression,true);assert.equal(result.read_only,true);
 assert.ok(calls.every(c=>['cura_configuration','cura_inspect','cura_settings'].includes(c)));
 await assert.rejects(()=>handle('cura_project_review',{file_path:file,override:true}),/only file_path/);
 assert.throws(()=>stagedProject(path.join(folder,'..','outside.3mf'),folder));
});
test('configuration changes during review invalidate the comparison',async t=>{
 const folder=fs.mkdtempSync(path.join(os.tmpdir(),'project-review-'));t.after(()=>fs.rmSync(folder,{recursive:true,force:true}));
 const file=path.join(folder,'sample.3mf');fs.writeFileSync(file,'fixture');let revision=0;
 const handle=createProjectReviewHandler({root:()=>folder,read:async()=>({scopes:[]}),cura:async name=>name==='cura_configuration'?{revision:String(++revision)}:{scene_revision:'same',extruders:[]}});
 await assert.rejects(()=>handle('cura_project_review',{file_path:file}),/changed during comparison/);
});
