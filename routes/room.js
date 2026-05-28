const express = require('express');
const QRCode = require('qrcode');
const router = express.Router();
const { requireLogin } = require('./middleware');
const realtime = require('../realtime');

function makeRoomCode() { return Math.random().toString(36).substring(2, 8).toUpperCase(); }

module.exports = db => {
  router.post('/create', requireLogin, (req, res) => {
    const code = makeRoomCode();
    db.query('INSERT INTO GameRoom (roomCode, hostID) VALUES (?, ?)', [code, req.session.user.userID], (err, result) => {
      if (err) return res.render('home', { error: 'Cannot create room.' });
      db.query('INSERT INTO Player (userID, roomID) VALUES (?, ?)', [req.session.user.userID, result.insertId], () => {
        res.redirect(`/room/${code}/waiting`);
      });
    });
  });

  router.post('/join', requireLogin, (req, res) => {
    const code = req.body.roomCode.toUpperCase();
    db.query('SELECT * FROM GameRoom WHERE roomCode = ?', [code], (err, rooms) => {
      if (err || !rooms.length) return res.render('home', { error: 'Room does not exist.' });
      if (rooms[0].status !== 'waiting') return res.render('home', { error: 'Game already started.' });
      db.query('INSERT IGNORE INTO Player (userID, roomID) VALUES (?, ?)', [req.session.user.userID, rooms[0].roomID], () => {
        realtime.emitWaitingUpdate(code);
        res.redirect(`/room/${code}/waiting`);
      });
    });
  });

  router.get('/:roomCode/waiting', requireLogin, (req, res) => {
    const code = req.params.roomCode;
    const sql = `SELECT r.*, u.username AS hostName FROM GameRoom r LEFT JOIN Users u ON r.hostID = u.userID WHERE r.roomCode = ?`;
    db.query(sql, [code], async (err, rooms) => {
      if (err || !rooms.length) return res.redirect('/home');
      const room = rooms[0];
      const qr = await QRCode.toDataURL(`http://localhost:3000/room/${code}/waiting`);
      db.query(`SELECT u.username, p.status FROM Player p JOIN Users u ON p.userID = u.userID WHERE p.roomID = ? AND p.status = 'active'`, [room.roomID], (e, players) => {
        res.render('waiting', { room, players: players || [], qr });
      });
    });
  });

  router.get('/:roomCode/questions', requireLogin, (req, res) => {
    const code = req.params.roomCode;
    db.query('SELECT * FROM GameRoom WHERE roomCode = ?', [code], (roomErr, rooms) => {
      if (roomErr || !rooms.length) return res.redirect('/home');
      if (rooms[0].hostID !== req.session.user.userID) return res.status(403).send('Only host can select questions.');

      db.query(`SELECT COALESCE(topic, 'Untitled') AS topic, COUNT(*) AS questionCount
                FROM Question
                GROUP BY COALESCE(topic, 'Untitled')
                ORDER BY topic`, (topicErr, topics) => {
        db.query('SELECT * FROM Question ORDER BY topic, difficulty, questionID', (err, questions) => {
          const selectedTopic = req.session.questionTopicByRoom && req.session.questionTopicByRoom[code]
            ? req.session.questionTopicByRoom[code]
            : '__all__';
          res.render('questions', {
            roomCode: code,
            topics: topics || [],
            selectedTopic,
            questions: questions || []
          });
        });
      });
    });
  });

  router.post('/:roomCode/questions', requireLogin, (req, res) => {
    const code = req.params.roomCode;
    const topic = req.body.topic || '__all__';
    db.query('SELECT * FROM GameRoom WHERE roomCode = ?', [code], (roomErr, rooms) => {
      if (roomErr || !rooms.length) return res.redirect('/home');
      if (rooms[0].hostID !== req.session.user.userID) return res.status(403).send('Only host can select questions.');

      req.session.questionTopicByRoom = req.session.questionTopicByRoom || {};
      req.session.questionTopicByRoom[code] = topic;
      req.session.save(() => res.redirect(`/room/${code}/waiting`));
    });
  });

  router.post('/:roomCode/start', requireLogin, (req, res) => {
    const code = req.params.roomCode;
    db.query('SELECT * FROM GameRoom WHERE roomCode = ?', [code], (err, rooms) => {
      if (err || !rooms.length) return res.redirect('/home');
      const room = rooms[0];
      if (room.hostID !== req.session.user.userID) return res.status(403).send('Only host can start the game.');

      const selectedTopic = req.session.questionTopicByRoom && req.session.questionTopicByRoom[code]
        ? req.session.questionTopicByRoom[code]
        : '__all__';
      const questionSql = selectedTopic === '__all__'
        ? 'SELECT questionID, difficulty FROM Question ORDER BY questionID'
        : 'SELECT questionID, difficulty FROM Question WHERE COALESCE(topic, "Untitled") = ? ORDER BY questionID';
      const questionParams = selectedTopic === '__all__' ? [] : [selectedTopic];

      db.query(questionSql, questionParams, (qErr, questions) => {
        if (qErr || !questions.length) {
          return res.render('waiting', { room, players: [], qr: '', error: 'No questions found for selected bank.' });
        }

        db.query('UPDATE GameRoom SET status = "playing" WHERE roomID = ?', [room.roomID]);
        db.query('INSERT INTO GameSession (roomID, startTime, totalQuestion, currentRound, status) VALUES (?, NOW(), ?, 1, "playing")', [room.roomID, Math.min(10, questions.length)], (e, result) => {
          if (e || !result) return res.redirect(`/room/${code}/waiting`);

          const values = questions.map((question, index) => [
            result.insertId,
            question.questionID,
            null,
            question.difficulty
          ]);
          db.query('INSERT INTO SessionQuestion (sessionID, questionID, roundNumber, difficulty) VALUES ?', [values], () => {
            realtime.emitGameStarted(code, result.insertId);
            res.redirect(`/game/${result.insertId}`);
          });
        });
      });
    });
  });

  router.post('/:roomCode/exit', requireLogin, (req, res) => {
    const code = req.params.roomCode;
    db.query('SELECT roomID FROM GameRoom WHERE roomCode = ?', [code], (err, rows) => {
      if (!rows || !rows.length) return res.redirect('/home');
      db.query('UPDATE Player SET status = "exited" WHERE userID = ? AND roomID = ?', [req.session.user.userID, rows[0].roomID], () => {
        realtime.emitWaitingUpdate(code);
        res.redirect('/home');
      });
    });
  });
  return router;
};
