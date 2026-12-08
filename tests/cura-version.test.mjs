import test from 'node:test';
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {curaVersionReport,assertCuraVersion,verifyCuraConnection} from '../src/cura-connection.mjs';

test('actual runtime version is reported; missing or wrong version fails closed',()=>{
  const s={cura_version:'5.14.0',process_id:123};
  assert.equal(curaVersionReport(s,'5.14').version_match,true);
  assert.match(curaVersionReport(s,'5.14').message,/5\.14\.0.*PID 123/);
  assert.throws(()=>assertCuraVersion({cura_version:'5.13.0'},'5.14'),/MISMATCH/);
  assert.throws(()=>assertCuraVersion({},'5.14'),/unreported/);
  assert.equal(assertCuraVersion({cura_version:'5.13.2'},'5.13').version_match,true);
});

test('live handshake rejects the wrong process version before any POST',async t=>{
  let version='5.13.0',posts=0;
  const server=createServer((req,res)=>{
    assert.equal(req.headers['x-cura-bridge-token'],'secret');
    if(req.method==='POST')posts++;
    res.end(JSON.stringify({schema_version:1,cura_version:version,process_id:123}));
  });
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));t.after(()=>server.close());
  const c={host:'127.0.0.1',port:server.address().port,token:'secret'};
  await assert.rejects(()=>verifyCuraConnection(c),/MISMATCH/);
  version=null;await assert.rejects(()=>verifyCuraConnection(c),/unreported/);
  version='5.14.0';assert.equal((await verifyCuraConnection(c)).version_match,true);
  assert.equal(posts,0);
});
