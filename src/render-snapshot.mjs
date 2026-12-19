/** Bounded view-only rendering parameters; no object transforms or printer IO. */
const number=(minimum,maximum,description)=>({type:'number',minimum,maximum,description});
const coordinates=description=>({type:'array',items:{type:'number',minimum:-10000,maximum:10000},minItems:3,maxItems:3,description});
export const renderSnapshotFields={
 representation:{type:'string',enum:['model_geometry','sliced_toolpath'],default:'model_geometry',description:'Bare model or all deposited slice features, including supports/interface, adhesion and tower. Sliced mode requires a finished slice and loaded Preview data; plugin 0.1.17.'},
 layer:{type:'integer',minimum:-1000,maximum:100000,description:'Inclusive top native layer marker in sliced_toolpath mode; defaults to final layer.'},
 minimum_layer:{type:'integer',minimum:-1000,maximum:100000,description:'Inclusive bottom marker in sliced_toolpath mode; defaults to the first layer, including raft.'},
 width:{type:'integer',minimum:64,maximum:2048,default:640},
 height:{type:'integer',minimum:64,maximum:2048,default:480},
 projection:{type:'string',enum:['perspective','orthographic'],default:'perspective'},
 target_mm:coordinates('Reference point in Cura world XYZ mm: Y up, bed center at [0,0,0]. Defaults to model-bounds center.'),
 camera_position_mm:coordinates('Optional exact virtual camera position; cannot combine with orbit azimuth/elevation/distance.'),
 azimuth_deg:number(-360,360,'Orbit around Y: 0 views from +Z, 90 from +X; default 45.'),
 elevation_deg:number(-90,90,'Above bed plane; 90 top-down, -90 underneath; default 30.'),
 roll_deg:number(-360,360,'Rotate virtual camera up toward its right axis; default 0.'),
 distance_mm:number(.1,10000,'Orbit distance from target; default auto-fit at zoom 1. Perspective apparent size changes with distance.'),
 zoom:number(.05,20,'Image magnification; default 1. Perspective changes FOV, orthographic changes vertical span. Does not scale the model.'),
 fov_y_deg:number(5,120,'Perspective-only vertical field of view before zoom; default 45.'),
 ortho_height_mm:number(.1,40000,'Orthographic-only vertical view span before zoom. Default auto-fit.')
};
export function validateRenderSnapshot(args={}){
 if(!args||typeof args!=='object'||Array.isArray(args)||Object.keys(args).some(k=>!Object.hasOwn(renderSnapshotFields,k)))throw Error('Only recognized render snapshot parameters are allowed');
 for(const [key,value]of Object.entries(args)){
  const field=renderSnapshotFields[key];
  if(field.type==='string'){
   if(!field.enum.includes(value))throw Error('Invalid '+key);
  }else if(field.type==='array'){
   if(!Array.isArray(value)||value.length!==3||value.some(v=>typeof v!=='number'||!Number.isFinite(v)||v< -10000||v>10000))throw Error(key+' requires three finite Cura XYZ coordinates');
  }else if(typeof value!=='number'||!Number.isFinite(value)||value<field.minimum||value>field.maximum||(field.type==='integer'&&!Number.isInteger(value)))throw Error('Invalid '+key);
 }
 const representation=args.representation??'model_geometry';
 if(representation!=='sliced_toolpath'&&['layer','minimum_layer'].some(k=>args[k]!==undefined))throw Error('Layer selection requires sliced_toolpath');
 if((args.minimum_layer??-1000)>(args.layer??100000))throw Error('minimum_layer cannot exceed layer');
 const projection=args.projection??'perspective';
 if(projection==='perspective'&&args.ortho_height_mm!==undefined)throw Error('ortho_height_mm requires orthographic projection');
 if(projection==='orthographic'&&args.fov_y_deg!==undefined)throw Error('fov_y_deg requires perspective projection');
 if(args.camera_position_mm&&['azimuth_deg','elevation_deg','distance_mm'].some(k=>args[k]!==undefined))throw Error('Choose camera_position_mm or orbit angles/distance, not both');
 return {...args};
}
