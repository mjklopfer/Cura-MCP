import os from 'node:os';
import path from 'node:path';

const version = process.env.CURA_MCP_CURA_VERSION || '5.14';
if (!/^\d+\.\d+$/.test(version)) throw new Error('CURA_MCP_CURA_VERSION must be major.minor');
// Mirrors Uranium's Resources.getConfigStoragePath(), where the plugin writes the
// connection file: Linux and other XDG desktops use XDG_CONFIG_HOME or ~/.config.
const xdgConfig = process.env.XDG_CONFIG_HOME || path.join(os.homedir(), '.config');
const configRoot = process.platform === 'darwin'
  ? path.join(os.homedir(), 'Library', 'Application Support')
  : process.platform === 'win32'
    ? process.env.APPDATA || path.join(os.homedir(), 'AppData', 'Roaming')
    : xdgConfig;

export const connectionPath = process.env.CURA_MCP_BRIDGE_CONNECTION_PATH ||
  path.join(configRoot, 'cura', version, 'cura-mcp-bridge.json');

// Configuration selects the intended version; only live status proves the connected one.
export const expectedCuraVersion = version;
export function curaVersionReport(status, expected = expectedCuraVersion) {
  const actual = typeof status?.cura_version === 'string' ? status.cura_version : null;
  const match = actual?.match(/^(\d+\.\d+)(?:\.|$)/);
  const matches = !!match && match[1] === expected;
  return {expected_cura_version: expected, actual_cura_version: actual,
    version_match: matches, process_id: status?.process_id ?? null,
    message: actual ? `Connected to UltiMaker Cura ${actual} (PID ${status?.process_id ?? 'unknown'}); expected ${expected}: ${matches ? 'match' : 'MISMATCH'}.`
      : `Connected Cura version is unreported; expected ${expected}. Update the bridge plugin before workspace operations.`};
}
export function assertCuraVersion(status, expected = expectedCuraVersion) {
  const report = curaVersionReport(status, expected);
  if (!report.version_match) throw new Error(report.message);
  return report;
}
export async function verifyCuraConnection(connection) {
  const response = await fetch(`http://${connection.host}:${connection.port}/v1/status`, {
    headers: {'X-Cura-Bridge-Token': connection.token}, signal: AbortSignal.timeout(4000)});
  if (!response.ok) throw new Error(`Cura version handshake failed (HTTP ${response.status}); no command sent.`);
  const status = await response.json();
  if (status?.schema_version !== 1) throw new Error('Invalid Cura version handshake; no command sent.');
  return assertCuraVersion(status);
}
