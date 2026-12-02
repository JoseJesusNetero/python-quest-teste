// One command for everything: `npm start`
// 1) installs the Python dependencies if they are missing (Flask),
// 2) starts the local API (app.py -> creates database.db automatically),
// 3) starts the Expo app.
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

function hasFlask(python) {
  return spawnSync(python, ['-c', 'import flask, werkzeug'], { stdio: 'ignore' }).status === 0;
}

function installDeps(python) {
  console.log('[api] Instalando dependências Python (requirements.txt)...');
  // Plain install first; then the variants some systems (Termux, Debian) require.
  const attempts = [
    [],
    ['--user'],
    ['--break-system-packages'],
    ['--user', '--break-system-packages'],
  ];
  for (const extra of attempts) {
    spawnSync(python, ['-m', 'pip', 'install', '-q', ...extra, '-r', 'requirements.txt'], {
      cwd: root,
      stdio: 'inherit',
    });
    if (hasFlask(python)) return true;
  }
  return false;
}

const python = findPython();
let api = null;

if (!python) {
  console.error('[api] Python 3 não encontrado. No Termux: pkg install python');
} else if (!hasFlask(python) && !installDeps(python)) {
  console.error('[api] Não foi possível instalar o Flask. Rode manualmente: pip install -r requirements.txt');
} else {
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
