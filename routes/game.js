const express = require('express');
const router = express.Router();
const { requireLogin } = require('./middleware');

module.exports = db => {
  router.get('/game/:sessionID/question', requireLogin, (req, res) => {
    const sessionID = req.params.sessionID;
    const difficulty = Number(req.query.difficulty);
    if (!Number.isInteger(difficulty) || difficulty < 1 || difficulty > 6) {
      return res.status(400).json({ error: 'Difficulty must be between 1 and 6.' });
    }

    const sessionSql = `SELECT gs.*, gr.roomCode, gr.roomID, gr.status AS roomStatus
                        FROM GameSession gs
                        JOIN GameRoom gr ON gs.roomID = gr.roomID
                        WHERE gs.sessionID = ?`;
    db.query(sessionSql, [sessionID], (err, sessions) => {
      if (err || !sessions.length) return res.status(404).json({ error: 'Game session not found.' });
      const session = sessions[0];
      if (session.status === 'ended' || session.roomStatus === 'ended') {
        return res.status(409).json({ error: 'Game has ended.' });
      }

      db.query('SELECT * FROM Player WHERE userID = ? AND roomID = ?', [req.session.user.userID, session.roomID], (playerErr, players) => {
        if (playerErr || !players.length) return res.status(403).json({ error: 'Player not found in this room.' });
        const player = players[0];
        if (player.status === 'finished' || player.answeredCount >= session.totalQuestion) {
          return res.status(409).json({ error: 'You have finished this game.' });
        }

        const roundNumber = player.answeredCount + 1;
        const questionSql = `SELECT q.*
                             FROM SessionQuestion sq
                             JOIN Question q ON sq.questionID = q.questionID
                             WHERE sq.sessionID = ?
                               AND sq.difficulty = ?
                               AND q.questionID NOT IN (
                                 SELECT ar.questionID
                                 FROM AnswerRecord ar
                                 WHERE ar.sessionID = ? AND ar.playerID = ?
                               )
                             ORDER BY RAND()
                             LIMIT 1`;
        db.query(questionSql, [sessionID, difficulty, sessionID, player.playerID], (qErr, questions) => {
          if (qErr || !questions.length) return res.status(404).json({ error: 'No question found for this difficulty.' });
          const question = questions[0];
          db.query('SELECT optionID, optionLabel, optionText FROM QuestionOption WHERE questionID = ? ORDER BY optionLabel', [question.questionID], (oErr, options) => {
            if (oErr) return res.status(500).json({ error: 'Cannot load question options.' });
            res.json({
              roundNumber,
              totalQuestion: session.totalQuestion,
              question: {
                questionID: question.questionID,
                content: question.content,
                difficulty: question.difficulty
              },
              options: options || []
            });
          });
        });
      });
    });
  });

  router.get('/game/:sessionID', requireLogin, (req, res) => {
    const sessionID = req.params.sessionID;
    const sessionSql = `SELECT gs.*, gr.roomCode, gr.roomID, gr.status AS roomStatus FROM GameSession gs JOIN GameRoom gr ON gs.roomID = gr.roomID WHERE gs.sessionID = ?`;
    db.query(sessionSql, [sessionID], (err, sessions) => {
      if (err || !sessions.length) return res.redirect('/home');
      const session = sessions[0];
      if (session.status === 'ended' || session.roomStatus === 'ended') return res.redirect(`/result/${sessionID}`);
      db.query('SELECT * FROM Player WHERE userID = ? AND roomID = ?', [req.session.user.userID, session.roomID], (e, players) => {
        if (!players.length) return res.redirect('/home');
        const player = players[0];
        if (player.status === 'finished') return res.redirect(`/result/${sessionID}`);

        const roundNumber = Math.min((player.answeredCount || 0) + 1, session.totalQuestion || 10);
        session.currentRound = roundNumber;
        db.query(`SELECT u.username, p.position, p.score, p.accuracy, p.status FROM Player p JOIN Users u ON p.userID = u.userID WHERE p.roomID = ? AND p.status IN ('active','finished') ORDER BY p.position DESC, p.score DESC`, [session.roomID], (lErr, leaderboard) => {
          res.render('game', { session, player, question: null, options: [], leaderboard: leaderboard || [] });
        });
      });
    });
  });

  router.get('/result/:sessionID', requireLogin, (req, res) => {
    const sql = `SELECT u.username, p.status, gr.finalPosition, gr.finalScore, gr.finalAccuracy, gr.ranking
                 FROM GameResult gr
                 JOIN Player p ON gr.playerID = p.playerID
                 JOIN Users u ON p.userID = u.userID
                 WHERE gr.sessionID = ? AND p.status IN ('active','finished')
                 ORDER BY gr.ranking ASC`;
    db.query(sql, [req.params.sessionID], (err, results) => res.render('result', { results: results || [] }));
  });
  return router;
};
