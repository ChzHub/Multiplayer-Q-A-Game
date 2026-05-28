const waitingPage = document.querySelector('.waiting-room');
const waitingRoomCode = waitingPage ? waitingPage.dataset.room : '';
const members = document.getElementById('members');

if (waitingRoomCode && typeof io === 'function') {
  const socket = io();
  socket.emit('joinRoom', waitingRoomCode);

  socket.on('waitingUpdate', data => {
    if (!members || !data || !Array.isArray(data.players)) return;
    members.innerHTML = '';
    data.players.forEach(player => {
      const item = document.createElement('li');
      item.textContent = `${player.username} - ${player.status}`;
      members.appendChild(item);
    });
  });

  socket.on('gameStarted', data => {
    if (data && data.sessionID) window.location.href = `/game/${data.sessionID}`;
  });
}

function confirmExit(){
  if(!confirm('Are you sure you want to quit?')) return;
  if(!confirm('Your score and answer records will not be saved.')) return;
  document.getElementById('exitForm').submit();
}
