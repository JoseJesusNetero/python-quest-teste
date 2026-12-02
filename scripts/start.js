// Starts the Python API (Flask + SQLite) and the Expo app with one command: npm start
const { spawn, spawnSync } = require('child_process');
const path = require('path');

const root = path.join(__dirname, '..');
const isWin = process.platform === 'win32';
const pythonCandidates = isWin ? ['python', 'py'] : ['python3', 'python'];

function findPython() {
  for (const cmd of pythonCandidates) {
    const r = spawnSync(cmd, ['--version'], { stdio: 'ignore' });
    if (r.status === 0) return cmd;
  }
  return null;
}

const python = findPython();
let api = null;

if (!python) {
  console.error('[api] Python não encontrado. Instale Python 3 para usar o login.');
} else {
  const hasFlask = spawnSync(python, ['-c', 'import flask, werkzeug'], { stdio: 'ignore' }).status === 0;
  if (!hasFlask) {
    console.log('[api] Instalando dependências Python (requirements.txt)...');
    spawnSync(python, ['-m', 'pip', 'install', '-q', '-r', 'requirements.txt'], { cwd: root, stdio: 'inherit' });
  }
  api = spawn(python, ['app.py'], { cwd: root, stdio: 'inherit' });
  api.on('exit', (code) => console.log(`[api] encerrado (${code})`));
}

const expoArgs = ['expo', 'start', ...process.argv.slice(2)];
const expo = spawn(isWin ? 'npx.cmd' : 'npx', ['--yes', ...expoArgs], { cwd: root, stdio: 'inherit' });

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
