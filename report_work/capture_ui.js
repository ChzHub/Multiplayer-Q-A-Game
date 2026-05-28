const fs = require('fs');
const path = require('path');
const pug = require('pug');
const QRCode = require('qrcode');

const root = path.resolve(__dirname, '..');
const outDir = path.join(__dirname, 'assets');
const css = fs.readFileSync(path.join(root, 'public', 'stylesheets', 'style.css'), 'utf8');

function writeHtml(name, html) {
  const styled = html.replace('<link rel="stylesheet" href="/stylesheets/style.css">', `<style>${css}</style>`);
  fs.writeFileSync(path.join(outDir, `${name}.html`), styled, 'utf8');
}

(async () => {
  fs.mkdirSync(outDir, { recursive: true });
  const user = { userID: 2, username: 'Host User', role: 'host' };
  const qr = await QRCode.toDataURL('http://localhost:3000/room/PYTHON/waiting');

  writeHtml('home', pug.renderFile(path.join(root, 'views', 'home.pug'), { user, error: null }));
  writeHtml('waiting', pug.renderFile(path.join(root, 'views', 'waiting.pug'), {
    user,
    error: null,
    room: { roomCode: 'PYTHON', hostID: 2 },
    players: [{ username: 'Host User', status: 'active' }, { username: 'Player Two', status: 'active' }],
    qr
  }));
  let gameHtml = pug.renderFile(path.join(root, 'views', 'game.pug'), {
    user,
    error: null,
    session: { roomCode: 'PYTHON', sessionID: 12, currentRound: 3, totalQuestion: 10 },
    player: { playerID: 2, position: 8, accuracy: 66.7 },
    leaderboard: [
      { username: 'Host User', position: 8, score: 2, accuracy: 66.7 },
      { username: 'Player Two', position: 5, score: 1, accuracy: 50.0 }
    ]
  });
  writeHtml('game-before-roll', gameHtml);
  gameHtml = gameHtml
    .replace('<span id="timer">--</span>', '<span id="timer">10</span>')
    .replace('<div class="dice-display" id="diceDisplay">1</div>', '<div class="dice-display" id="diceDisplay">4</div>')
    .replace('id="difficultyInput" type="number" min="1" max="6" value="1"', 'id="difficultyInput" type="number" min="1" max="6" value="4"')
    .replace('<span id="diceValue">--</span>', '<span id="diceValue">4</span>')
    .replace('<p id="questionPlaceholder">', '<p class="hidden" id="questionPlaceholder">')
    .replace('<form class="hidden" id="answerForm"', '<form id="answerForm"')
    .replace('<p id="questionText"></p>', '<p id="questionText">What is the output when a Python for loop reaches a break statement?</p>')
    .replace('<div id="options"></div>', '<div id="options"><label class="option"><input type="radio" checked>A. The loop exits immediately</label><label class="option"><input type="radio">B. The loop repeats forever</label><label class="option"><input type="radio">C. Python raises an error</label><label class="option"><input type="radio">D. The next loop iteration always runs</label></div>');
  writeHtml('game-question', gameHtml);
  writeHtml('result', pug.renderFile(path.join(root, 'views', 'result.pug'), {
    user,
    error: null,
    results: [
      { ranking: 1, username: 'Host User', finalPosition: 21, finalScore: 8, finalAccuracy: 80 },
      { ranking: 2, username: 'Player Two', finalPosition: 16, finalScore: 6, finalAccuracy: 60 }
    ]
  }));
  console.log(`Rendered UI HTML in ${outDir}`);
})().catch(error => {
  console.error(error);
  process.exit(1);
});
