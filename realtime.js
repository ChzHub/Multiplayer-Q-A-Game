const { Server } = require('socket.io');

let io;
let db;

function getWaitingState(roomCode, callback) {
  const roomSql = `SELECT r.*, u.username AS hostName
                   FROM GameRoom r
                   LEFT JOIN Users u ON r.hostID = u.userID
                   WHERE r.roomCode = ?`;
  db.query(roomSql, [roomCode], (err, rooms) => {
    if (err || !rooms.length) return callback(err || new Error('Room not found'));

    const room = rooms[0];
    const playersSql = `SELECT u.username, p.status
                        FROM Player p
                        JOIN Users u ON p.userID = u.userID
                        WHERE p.roomID = ? AND p.status = 'active'
                        ORDER BY p.playerID ASC`;
    db.query(playersSql, [room.roomID], (playerErr, players) => {
      callback(playerErr, { room, players: players || [] });
    });
  });
}

function getLeaderboard(roomCode, callback) {
  const sql = `SELECT u.username, p.position, p.score, p.accuracy, p.status
               FROM Player p
               JOIN Users u ON p.userID = u.userID
               JOIN GameRoom r ON p.roomID = r.roomID
               WHERE r.roomCode = ? AND p.status IN ('active','finished')
               ORDER BY p.position DESC, p.score DESC`;
  db.query(sql, [roomCode], (err, leaderboard) => {
    callback(err, leaderboard || []);
  });
}

function init(server, database) {
  db = database;
  io = new Server(server);

  io.on('connection', socket => {
    socket.on('joinRoom', roomCode => {
      if (!roomCode) return;
      socket.join(roomCode);

      getWaitingState(roomCode, (err, state) => {
        if (!err) socket.emit('waitingUpdate', state);
      });

      getLeaderboard(roomCode, (err, leaderboard) => {
        if (!err) socket.emit('gameUpdate', { leaderboard });
      });
    });
  });

  return io;
}

function emitWaitingUpdate(roomCode) {
  if (!io || !db || !roomCode) return;
  getWaitingState(roomCode, (err, state) => {
    if (!err) io.to(roomCode).emit('waitingUpdate', state);
  });
}

function emitGameUpdate(roomCode) {
  if (!io || !db || !roomCode) return;
  getLeaderboard(roomCode, (err, leaderboard) => {
    if (!err) io.to(roomCode).emit('gameUpdate', { leaderboard });
  });
}

function emitGameStarted(roomCode, sessionID) {
  if (!io || !roomCode || !sessionID) return;
  io.to(roomCode).emit('gameStarted', { sessionID });
}

function emitGameEnded(roomCode, sessionID) {
  if (!io || !roomCode || !sessionID) return;
  io.to(roomCode).emit('gameEnded', { sessionID });
}

module.exports = {
  init,
  emitWaitingUpdate,
  emitGameUpdate,
  emitGameStarted,
  emitGameEnded
};
