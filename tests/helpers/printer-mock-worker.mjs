import {copyFile,chmod} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
export async function isolatePrinterWorker(folder){
  // POSIX executable wrapper keeps Linux/macOS test requests out of real keyrings.
  if(process.platform==='win32')return;
  const target=path.join(folder,'anonymous-loopback-worker');
  await copyFile(fileURLToPath(new URL('../fixtures/printer_mock_worker.py',import.meta.url)),target);
  await chmod(target,0o700);
  process.env.CURA_MCP_PYTHON=target;
}
