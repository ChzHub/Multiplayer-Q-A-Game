const socket = io();
const page = document.querySelector('.game-page');
const roomCode = page ? page.dataset.room : '';
if (roomCode) socket.emit('joinRoom', roomCode);

let seconds = 10;
let interval = null;
let questionLoaded = false;
const timer = document.getElementById('timer');
const timeoutInput = document.getElementById('timeoutInput');
const form = document.getElementById('answerForm');
const diceValue = document.getElementById('diceValue');
const diceInput = document.getElementById('diceInput');
const diceBtn = document.getElementById('diceBtn');
const difficultyBtn = document.getElementById('difficultyBtn');
const difficultyInput = document.getElementById('difficultyInput');
const diceDisplay = document.getElementById('diceDisplay');
const questionInput = document.getElementById('questionInput');
const questionText = document.getElementById('questionText');
const questionPlaceholder = document.getElementById('questionPlaceholder');
const options = document.getElementById('options');
const roundValue = document.getElementById('roundValue');
const totalQuestion = document.getElementById('totalQuestion');
const sessionInput = form ? form.querySelector('input[name="sessionID"]') : null;
const exitGameBtn = document.getElementById('exitGameBtn');
const gameExitForm = document.getElementById('gameExitForm');

if (diceBtn) {
  diceBtn.addEventListener('click', () => {
    if (questionLoaded) return;
    rollDice();
  });
}

if (difficultyBtn) {
  difficultyBtn.addEventListener('click', () => {
    if (questionLoaded) return;
    const difficulty = clampDifficulty(difficultyInput.value);
    selectDifficulty(difficulty);
  });
}

if (exitGameBtn && gameExitForm) {
  exitGameBtn.addEventListener('click', () => {
    if (!confirm('Are you sure you want to quit this room?')) return;
    if (!confirm('Your current game result will not be saved as a final ranking.')) return;
    gameExitForm.submit();
  });
}

function rollDice() {
  setControlsDisabled(true);
  let ticks = 0;
  const rolling = setInterval(() => {
    const value = Math.floor(Math.random() * 6) + 1;
    setDiceFace(value);
    ticks++;
    if (ticks >= 12) {
      clearInterval(rolling);
      const dice = Math.floor(Math.random() * 6) + 1;
      setDiceFace(dice);
      selectDifficulty(dice);
    }
  }, 70);
}

function setDiceFace(value) {
  diceValue.textContent = value;
  diceDisplay.textContent = value;
  diceDisplay.classList.remove('rolling');
  void diceDisplay.offsetWidth;
  diceDisplay.classList.add('rolling');
}

function clampDifficulty(value) {
  const difficulty = Number(value);
  if (!Number.isInteger(difficulty)) return 1;
  return Math.min(6, Math.max(1, difficulty));
}

async function selectDifficulty(difficulty) {
  setControlsDisabled(true);
  diceInput.value = difficulty;
  diceValue.textContent = difficulty;
  difficultyInput.value = difficulty;

  try {
    const response = await fetch(`/game/${sessionInput.value}/question?difficulty=${difficulty}`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Cannot load question.');
    showQuestion(data);
    startTimer();
  } catch (error) {
    questionPlaceholder.textContent = error.message;
    setControlsDisabled(false);
  }
}

function showQuestion(data) {
  questionLoaded = true;
  questionInput.value = data.question.questionID;
  questionText.textContent = data.question.content;
  questionPlaceholder.classList.add('hidden');
  form.classList.remove('hidden');
  options.innerHTML = '';
  if (roundValue) roundValue.textContent = data.roundNumber;
  if (totalQuestion) totalQuestion.textContent = data.totalQuestion;

  data.options.forEach(option => {
    const label = document.createElement('label');
    label.className = 'option';
    const input = document.createElement('input');
    input.type = 'radio';
    input.name = 'selectedOptionID';
    input.value = option.optionID;
    input.required = true;
    label.appendChild(input);
    label.appendChild(document.createTextNode(`${option.optionLabel}. ${option.optionText}`));
    options.appendChild(label);
  });
}

function startTimer() {
  seconds = 10;
  timer.textContent = seconds;
  interval = setInterval(() => {
    if (!timer || !form) return;
    seconds--;
    timer.textContent = seconds;
    if (seconds <= 0) {
      clearInterval(interval);
      timeoutInput.value = 'true';
      form.submit();
    }
  }, 1000);
}

function setControlsDisabled(disabled) {
  if (diceBtn) diceBtn.disabled = disabled;
  if (difficultyBtn) difficultyBtn.disabled = disabled;
  if (difficultyInput) difficultyInput.disabled = disabled;
}

document.addEventListener('keydown', e => {
  if (e.key === 'Enter' && form && questionLoaded) form.requestSubmit();
  if (e.key === 'Escape') history.back();
});

socket.on('gameUpdate', data => {
  if (!data || !Array.isArray(data.leaderboard)) return;
  const leaderboard = document.getElementById('leaderboard');
  if (!leaderboard) return;

  leaderboard.innerHTML = `
    <tr>
      <th>Player</th>
      <th>Position</th>
      <th>Score</th>
      <th>Accuracy</th>
    </tr>
  `;

  data.leaderboard.forEach(item => {
    const row = document.createElement('tr');
    row.innerHTML = `
      <td></td>
      <td></td>
      <td></td>
      <td></td>
    `;
    row.children[0].textContent = item.username;
    row.children[1].textContent = item.position;
    row.children[2].textContent = item.score;
    row.children[3].textContent = item.accuracy;
    leaderboard.appendChild(row);
  });
});
socket.on('pauseGame', data => alert(data.paused ? 'Game paused' : 'Game resumed'));
socket.on('gameEnded', data => {
  if (data && data.sessionID) window.location.href = `/result/${data.sessionID}`;
});
