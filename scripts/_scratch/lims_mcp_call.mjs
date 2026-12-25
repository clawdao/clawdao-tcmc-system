// 直连 limschain stdio MCP 服务的最小客户端（本会话无 call_mcp_tool 函数时的等价通道）
// 用法:
//   node scripts/_scratch/lims_mcp_call.mjs list
//   node scripts/_scratch/lims_mcp_call.mjs call <toolName> '<jsonArgs>'
// 凭据从桌面 store.bin 的 mcp_env::limschain 读取，仅注入子进程环境，不打印。
import { spawn } from 'node:child_process';
import { readFileSync } from 'node:fs';
import os from 'node:os';

const STORE = os.homedir() + '/Library/Application Support/net.ddn.clawdao/store.bin';
const SERVER = '/Users/imfly/Documents/projects/Agents/clawdao-limschain-mcp/bin/lims-mcp.mjs';

const store = JSON.parse(readFileSync(STORE, 'utf8'));
const env = { ...process.env, ...(store['mcp_env::limschain'] || {}) };

const mode = process.argv[2];
const toolName = process.argv[3];
const args = process.argv[4] ? JSON.parse(process.argv[4]) : {};

const child = spawn('node', [SERVER], { env, stdio: ['pipe', 'pipe', 'pipe'] });
let buf = '';
const pending = new Map();
let nextId = 1;
child.stderr.on('data', (d) => process.stderr.write('[srv] ' + d.toString().slice(0, 500)));
child.stdout.on('data', (d) => {
  buf += d.toString();
  let idx;
  while ((idx = buf.indexOf('\n')) >= 0) {
    const line = buf.slice(0, idx).trim();
    buf = buf.slice(idx + 1);
    if (!line) continue;
    let msg;
    try { msg = JSON.parse(line); } catch { continue; }
    if (msg.id && pending.has(msg.id)) {
      pending.get(msg.id)(msg);
      pending.delete(msg.id);
    }
  }
});
function rpc(method, params) {
  const id = nextId++;
  return new Promise((resolve, reject) => {
    pending.set(id, resolve);
    child.stdin.write(JSON.stringify({ jsonrpc: '2.0', id, method, params }) + '\n');
    setTimeout(() => reject(new Error('timeout ' + method)), 60000);
  });
}
function notify(method, params) {
  child.stdin.write(JSON.stringify({ jsonrpc: '2.0', method, params }) + '\n');
}
const timer = setTimeout(() => { console.error('GLOBAL TIMEOUT'); child.kill(); process.exit(3); }, 120000);
try {
  await rpc('initialize', { protocolVersion: '2024-11-05', capabilities: {}, clientInfo: { name: 'scratch-client', version: '0.0.1' } });
  notify('notifications/initialized', {});
  if (mode === 'list') {
    const r = await rpc('tools/list', {});
    for (const t of r.result.tools) {
      console.log('-', t.name, '::', (t.description || '').split('\n')[0].slice(0, 110));
    }
  } else if (mode === 'schema') {
    const r = await rpc('tools/list', {});
    const t = r.result.tools.find((x) => x.name === toolName);
    console.log(JSON.stringify(t, null, 1).slice(0, 9000));
  } else if (mode === 'call') {
    const r = await rpc('tools/call', { name: toolName, arguments: args });
    console.log(JSON.stringify(r.result ?? r.error, null, 1).slice(0, 12000));
  }
} catch (e) {
  console.error('ERR', e.message);
  process.exitCode = 1;
} finally {
  clearTimeout(timer);
  child.kill();
}