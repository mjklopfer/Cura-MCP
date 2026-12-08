#!/usr/bin/env python3
"""Test-only real HTTP worker: anonymous loopback mocks, never a credential store."""
import io,json,runpy,sys
from urllib.parse import urlsplit
request=json.load(sys.stdin)
if urlsplit(request['base_url']).hostname not in {'127.0.0.1','::1'}:
    raise RuntimeError('Test worker refuses non-loopback origins')
if request.get('path','').startswith('/api/v1/auth/'):
    raise RuntimeError('Test worker refuses credential pairing')
worker=runpy.run_path(sys.argv[1],run_name='isolated_printer_test_worker')
worker['main'].__globals__['keychain']=lambda *args:None
sys.stdin=io.StringIO(json.dumps(request))
print(json.dumps(worker['main']()))
