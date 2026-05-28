const express = require('express');
const router = express.Router();
const { requireLogin } = require('./middleware');
const realtime = require('../realtime');

module.exports = db => {
  router.post('/submit', requireLogin, (req, res) => {
    const { sessionID, playerID, questionID, selectedOptionID, dice, timeTaken, timeout } = req.body;
    const sessionSql = `SELECT gs.*, gr.roomCode, gr.roomID
                        FROM GameSession gs
                        JOIN GameRoom gr ON gs.roomID = gr.roomID
                        WHERE gs.sessionID = ?`;

    db.query(sessionSql, [sessionID], (sessionErr, sessions) => {
      if (sessionErr || !sessions.length) return res.redirect('/home');
      const session = sessions[0];
      if (session.status === 'ended') return res.redirect(`/result/${sessionID}`);

      db.query('SELECT * FROM Player WHERE playerID = ? AND userID = ? AND roomID = ?', [playerID, req.session.user.userID, session.roomID], (playerErr, players) => {
        if (playerErr || !players.length) return res.redirect('/home');
        const player = players[0];
        if (player.answeredCount >= session.totalQuestion) return finishTurn(session, player, res);

        const roundNumber = player.answeredCount + 1;
        if (timeout === 'true') return saveAnswer(session, roundNumber, 'timeout', false, null);

        db.query('SELECT isCorrect FROM QuestionOption WHERE optionID = ?', [selectedOptionID], (err, rows) => {
          const correct = rows.length && rows[0].isCorrect === 1;
          saveAnswer(session, roundNumber, correct ? 'correct' : 'wrong', correct, selectedOptionID);
        });
      });
    });

    function saveAnswer(session, roundNumber, status, isCorrect, optionID) {
      const move = isCorrect ? Number(dice || 1) : -1;
      const sql = `INSERT INTO AnswerRecord (sessionID, playerID, questionID, selectedOptionID, answerStatus, isCorrect, timeTaken, roundNumber)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)`;
      db.query(sql, [sessionID, playerID, questionID, optionID, status, isCorrect, timeTaken || 10, roundNumber], () => {
        const update = isCorrect
          ? `UPDATE Player
             SET position = position + ?,
                 score = score + 1,
                 correctCount = correctCount + 1,
                 answeredCount = answeredCount + 1,
                 accuracy = (correctCount + 1) / (answeredCount + 1) * 100,
                 status = IF(answeredCount + 1 >= ?, 'finished', status)
             WHERE playerID = ?`
          : `UPDATE Player
             SET position = GREATEST(position - 1, 0),
                 answeredCount = answeredCount + 1,
                 accuracy = correctCount / (answeredCount + 1) * 100,
                 status = IF(answeredCount + 1 >= ?, 'finished', status)
             WHERE playerID = ?`;
        const params = isCorrect ? [move, session.totalQuestion, playerID] : [session.totalQuestion, playerID];
        db.query(update, params, () => {
          finishTurn(session, { playerID }, res);
        });
      });
    }

    function finishTurn(session, player, res) {
      realtime.emitGameUpdate(session.roomCode);
      db.query('SELECT COUNT(*) AS remaining FROM Player WHERE roomID = ? AND status = "active" AND answeredCount < ?', [session.roomID, session.totalQuestion], (countErr, rows) => {
        const remaining = rows && rows.length ? rows[0].remaining : 0;
        if (remaining > 0) return res.redirect(`/game/${session.sessionID}`);

        finishGame(session, () => {
          realtime.emitGameEnded(session.roomCode, session.sessionID);
          res.redirect(`/result/${session.sessionID}`);
        });
      });
    }

    function finishGame(session, callback) {
      db.query('UPDATE GameSession SET status = "ended", endTime = NOW(), currentRound = totalQuestion WHERE sessionID = ?', [session.sessionID]);
      db.query('UPDATE GameRoom SET status = "ended" WHERE roomID = ?', [session.roomID]);
      db.query('UPDATE Player SET status = "finished" WHERE roomID = ? AND status = "active"', [session.roomID], () => {
        db.query('DELETE FROM GameResult WHERE sessionID = ?', [session.sessionID], () => {
          db.query(`SELECT playerID, position, score, accuracy
                    FROM Player
                    WHERE roomID = ? AND status = 'finished'
                    ORDER BY position DESC, score DESC, accuracy DESC`, [session.roomID], (playerErr, players) => {
            if (playerErr || !players.length) return callback();
            const values = players.map((item, index) => [
              session.sessionID,
              item.playerID,
              item.position,
              item.score,
              item.accuracy,
              index + 1
            ]);
            db.query(`INSERT INTO GameResult
                      (sessionID, playerID, finalPosition, finalScore, finalAccuracy, ranking)
                      VALUES ?`, [values], callback);
          });
        });
      });
    }
  });
  return router;
};
