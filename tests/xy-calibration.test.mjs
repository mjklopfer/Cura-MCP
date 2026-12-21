import test from 'node:test';
import assert from 'node:assert/strict';
import {createXYHandler} from '../src/xy-calibration.mjs';
const plan='confirm_xy_calibration',execute='printer_xy_calibration_execute';
const pair={action:'apply',x:0.5,y:2};
const approval={approval_confirmed:true,snapshot_choice:'viewed'};
function fixture(){
  const f={time:0,config:1,host:'http://localhost',calls:[]};
  f.call=createXYHandler({origin:()=>f.host,now:()=>f.time,cura:async()=>f.config,
    record:async()=>null,invoke:async a=>{
      f.calls.push(a.operation);
      return {fingerprint:'a'.repeat(64),state:{identity:'fixture',step:'X_OFFSET'}};
    }});
  return f;
}
test('explicit approval for exactly one action',async()=>{
  const f=fixture();
  const {confirmation_token}=await f.call(plan,pair);
  const args={...pair,...approval,confirmation_token};
  await f.call(execute,args);
  await assert.rejects(f.call(execute,args));
  assert.deepEqual(f.calls,['xy_plan','xy_execute']);
});
test('reject stale, mismatched or unapproved writes',async()=>{
  for(const change of [(f,a)=>f.time=300000,(f,a)=>f.config++,(f,a)=>f.host='http://other',
    (f,a)=>a.x=1,(f,a)=>a.approval_confirmed=false,(f,a)=>a.snapshot_choice='maybe',
    (f,a)=>a.command='START']){
    const f=fixture();
    const {confirmation_token}=await f.call(plan,pair);
    const a={...approval,...pair,confirmation_token};
    change(f,a);
    await assert.rejects(f.call(execute,a));
    assert.deepEqual(f.calls,['xy_plan']);
  }
});
test('status never advances a waiting prompt',async()=>{
  const f=fixture();
  await f.call('printer_xy_calibration_status',{wait_seconds:12});
  await assert.rejects(f.call(plan,{...pair,y:2.25}));
  await assert.rejects(f.call(plan,{...pair,approval_confirmed:true}));
  assert.deepEqual(f.calls,['xy_status']);
});
