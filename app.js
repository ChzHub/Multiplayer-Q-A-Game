const createError = require('http-errors');
const express = require('express');
const path = require('path');
const cookieParser = require('cookie-parser');
const logger = require('morgan');
const session = require('express-session');
const mysql = require('mysql2');
const http = require('http');
const realtime = require('./realtime');
const PORT = 3000;
const app = express();

const db = mysql.createConnection({
  host: 'localhost',
  user: 'root',
  password: '123456',
  database: 'game_system'
});

db.connect(err => {
  if (err) console.error('MySQL connection failed:', err.message);
  else console.log('MySQL connected');
});

app.set('views', path.join(__dirname, 'views'));
app.set('view engine', 'pug');

app.use(logger('dev'));
app.use(express.json());
app.use(express.urlencoded({ extended: false }));
app.use(cookieParser());
app.use(session({
  secret: 'mazgame-secret',
  resave: false,
  saveUninitialized: false
}));
app.use(express.static(path.join(__dirname, 'public')));

app.use((req, res, next) => {
  res.locals.user = req.session.user || null;
  res.locals.error = null;
  next();
});

const authRouter = require('./routes/auth')(db);
const homeRouter = require('./routes/home')(db);
const roomRouter = require('./routes/room')(db);
const gameRouter = require('./routes/game')(db);
const answerRouter = require('./routes/answer')(db);

app.use('/', authRouter);
app.use('/', homeRouter);
app.use('/room', roomRouter);
app.use('/', gameRouter);
app.use('/answer', answerRouter);

app.use((req, res, next) => next(createError(404)));
app.use((err, req, res, next) => {
  res.status(err.status || 500);
  res.render('error', { message: err.message, error: err });
});

app.locals.db = db;

if (require.main === module) {
  const server = http.createServer(app);
  realtime.init(server, db);
  server.listen(PORT, () => {
    console.log(`Server running on http://localhost:${PORT}`);
  });
}

module.exports = app;
