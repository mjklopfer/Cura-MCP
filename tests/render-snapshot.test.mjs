import test from 'node:test';
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {mkdtemp,writeFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {validateRenderSnapshot} from '../src/render-snapshot.mjs';

test('view parameters reject nonfinite, oversized or ambiguous requests',()=>{
 for(const args of [{width:1},{height:Infinity},{zoom:NaN},{distance_mm:0},{target_mm:[0,0]},
  {camera_position_mm:[0,0,100],azimuth_deg:0},{projection:'orthographic',fov_y_deg:45},
  {color_scheme:'uniform'},{representation:'sliced_toolpath',color_scheme:'uniform',uniform_color:'#abc'},{representation:'sliced_toolpath',extruder_colors:['#FF0000']},{representation:'sliced_toolpath',color_scheme:'extruder',extruder_colors:['red']},{layer:10},{representation:'sliced_toolpath',layer:4,minimum_layer:5},{representation:'sliced_toolpath',layer:1.5},{ortho_height_mm:20},{target_mm:[0,true,0]},{script:'run'}])assert.throws(()=>validateRenderSnapshot(args));
 const args={projection:'orthographic',target_mm:[0,23,0],azimuth_deg:90,elevation_deg:90,roll_deg:45,zoom:2};
 assert.deepEqual(validateRenderSnapshot(args),args);
 const slice={representation:'sliced_toolpath',minimum_layer:-3,layer:60,azimuth_deg:90};
 assert.deepEqual(validateRenderSnapshot(slice),slice);
 for(const color of [{color_scheme:'uniform',uniform_color:'#808080'},{color_scheme:'extruder',extruder_colors:['#FF0000','#008000']}]){const a={representation:'sliced_toolpath',...color};assert.deepEqual(validateRenderSnapshot(a),a);}
});

test('offscreen rendering uses only authenticated render command and returns view metadata',async t=>{
 const calls=[];const server=createServer(async(req,res)=>{
  assert.equal(req.headers['x-cura-bridge-token'],'fixture-token');
  if(req.url==='/v1/status')return res.end(JSON.stringify({schema_version:1,cura_version:'5.14.0'}));
  let body='';for await(const b of req)body+=b;
  calls.push({url:req.url,payload:JSON.parse(body)});
  res.end(JSON.stringify({image_png:'fixture',view:JSON.parse(body),model_transforms_changed:false}));
 });
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));t.after(()=>server.close());
 const folder=await mkdtemp(path.join(tmpdir(),'cura-render-'));t.after(()=>rm(folder,{recursive:true,force:true}));
 const conn=path.join(folder,'connection.json');await writeFile(conn,JSON.stringify({host:'127.0.0.1',port:server.address().port,token:'fixture-token'}));
 process.env.CURA_MCP_BRIDGE_CONNECTION_PATH=conn;
 const {handleCuraApi,curaApiTools}=await import('../src/cura-api.mjs');
 const tool=curaApiTools.find(t=>t.name==='cura_render_snapshot');assert.equal(tool.annotations.readOnlyHint,true);
 const args={camera_position_mm:[20,60,100],target_mm:[0,23,0],width:800,height:600,zoom:1.5};
 assert.equal((await handleCuraApi(tool.name,args)).image_png,'fixture');
 assert.deepEqual(calls,[{url:'/v1/commands/render_snapshot',payload:args}]);
 await assert.rejects(()=>handleCuraApi(tool.name,{zoom:NaN}));
 assert.equal(calls.length,1);
});
