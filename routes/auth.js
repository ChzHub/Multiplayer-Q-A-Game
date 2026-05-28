const express = require('express');
const bcrypt = require('bcrypt');
const router = express.Router();

module.exports = db => {
  router.get('/', (req, res) => res.redirect('/login'));

  router.get('/login', (req, res) => res.render('login'));

  router.post('/login', (req, res) => {
    const { email, password } = req.body;
    db.query('SELECT * FROM Users WHERE email = ?', [email], async (err, rows) => {
      if (err) return res.render('login', { error: 'Database error.' });
      if (!rows.length) return res.render('login', { error: 'Invalid email or password.' });
      const user = rows[0];
      const ok = await bcrypt.compare(password, user.password);
      if (!ok) return res.render('login', { error: 'Invalid email or password.' });
      req.session.user = { userID: user.userID, username: user.username, email: user.email, role: user.role };
      res.redirect('/home');
    });
  });

  router.get('/register', (req, res) => res.render('register'));

  router.post('/register', async (req, res) => {
    const { username, email, password, role } = req.body;
    const hashed = await bcrypt.hash(password, 10);
    db.query('INSERT INTO Users (username, email, password, role) VALUES (?, ?, ?, ?)',
      [username, email, hashed, role || 'student'],
      err => {
        if (err) return res.render('register', { error: 'Email already exists or database error.' });
        res.redirect('/login');
      });
  });

  router.get('/check-email', (req, res) => {
    db.query('SELECT userID FROM Users WHERE email = ?', [req.query.email], (err, rows) => {
      if (err) return res.json({ available: false });
      res.json({ available: rows.length === 0 });
    });
  });

  router.get('/logout', (req, res) => req.session.destroy(() => res.redirect('/login')));
  return router;
};
