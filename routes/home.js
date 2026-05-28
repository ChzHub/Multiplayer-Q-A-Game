const express = require('express');
const router = express.Router();
const { requireLogin } = require('./middleware');

module.exports = db => {
  router.get('/home', requireLogin, (req, res) => res.render('home'));

  router.get('/history', requireLogin, (req, res) => {
    const sql = `SELECT gr.*, gs.sessionID, gr.ranking, gr.finalScore, gr.finalAccuracy, gr.finalPosition
                 FROM GameResult gr
                 JOIN Player p ON gr.playerID = p.playerID
                 JOIN GameSession gs ON gr.sessionID = gs.sessionID
                 WHERE p.userID = ? AND p.status = 'finished'
                 ORDER BY gr.resultID DESC`;
    db.query(sql, [req.session.user.userID], (err, records) => {
      res.render('history', { records: records || [] });
    });
  });
  return router;
};
