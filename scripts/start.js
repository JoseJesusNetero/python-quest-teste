// Um comando para tudo: `npm start`
// 1) compila a API Java Spring Boot (backend/) se o código mudou,
// 2) inicia a API em http://localhost:5055 (cria backend/data/pythonquestdb sozinha),
// 3) inicia o app Expo.
//
//   npm start            -> API + Expo
//   npm run api          -> só a API
//   npm run expo         -> só o Expo
const { spawn, spawnSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const root = path.join(__dirname, '..');
const backend = path.join(root, 'backend');
const jar = path.join(backend, 'target', 'pythonquest-api.jar');
const isWin = process.platform === 'win32';

const args = process.argv.slice(2);
const apiOnly = args.includes('--api-only');
const noApi = args.includes('--no-api') || process.env.SKIP_API === '1';
const expoArgs = args.filter((a) => a !== '--api-only' && a !== '--no-api');

function javaMajor() {
  const r = spawnSync('java', ['-version'], { encoding: 'utf8', shell: isWin });
  if (r.status !== 0) return null;
  const m = /version "(\d+)(?:\.(\d+))?/.exec(`${r.stderr}${r.stdout}`);
  if (!m) return null;
  return m[1] === '1' ? Number(m[2]) : Number(m[1]); // "1.8" => 8
}

function hasMaven() {
  return spawnSync('mvn', ['-v'], { stdio: 'ignore', shell: isWin }).status === 0;
}

function newestMtime(target) {
  let newest = 0;
  const stack = [target];
  while (stack.length) {
    const p = stack.pop();
    let st;
    try {
      st = fs.statSync(p);
    } catch {
      continue;
    }
    if (st.isDirectory()) fs.readdirSync(p).forEach((f) => stack.push(path.join(p, f)));
    else newest = Math.max(newest, st.mtimeMs);
  }
  return newest;
}

function jarIsFresh() {
  if (!fs.existsSync(jar)) return false;
  const built = fs.statSync(jar).mtimeMs;
  return built >= Math.max(newestMtime(path.join(backend, 'src')), newestMtime(path.join(backend, 'pom.xml')));
}

function startApi() {
  const major = javaMajor();
  if (!major || major < 17) {
    console.error('[api] Java 17+ não encontrado. No Termux: pkg install openjdk-17 maven');
    return null;
  }
  if (!jarIsFresh()) {
    if (!hasMaven()) {
      console.error('[api] Maven não encontrado. No Termux: pkg install maven');
      return null;
    }
    console.log('[api] Compilando o backend Spring Boot (a primeira vez baixa as dependências e demora)...');
    const build = spawnSync('mvn', ['-q', '-DskipTests', 'package'], { cwd: backend, stdio: 'inherit', shell: isWin });
    if (build.status !== 0 || !fs.existsSync(jar)) {
      console.error('[api] Falha ao compilar o backend. Rode "cd backend && mvn package" para ver o erro.');
      return null;
    }
  }
  const child = spawn('java', ['-jar', jar], { cwd: backend, stdio: 'inherit', shell: isWin });
  child.on('exit', (code) => console.log(`[api] encerrada (${code})`));
  return child;
}

const api = noApi ? null : startApi();

if (apiOnly) {
  if (!api) process.exit(1);
  api.on('exit', (code) => process.exit(code ?? 0));
  process.on('SIGINT', () => api.kill());
  process.on('SIGTERM', () => api.kill());
} else {
  const expo = spawn(isWin ? 'npx.cmd' : 'npx', ['--yes', 'expo', 'start', ...expoArgs], {
    cwd: root,
    stdio: 'inherit',
  });
  const stop = () => {
    if (api) api.kill();
    expo.kill();
  };
  expo.on('exit', (code) => {
    if (api) api.kill();
    process.exit(code ?? 0);
  });
  process.on('SIGINT', stop);
  process.on('SIGTERM', stop);
}
