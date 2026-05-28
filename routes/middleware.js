function requireLogin(req, res, next) {
  if (!req.session.user) return res.redirect('/login');
  next();
}
function requireHost(req, res, next) {
  if (!req.session.user || req.session.user.role !== 'host') return res.status(403).send('Host only');
  next();
}
module.exports = { requireLogin, requireHost };
