const jwt = require('jsonwebtoken');

const JWT_SECRET = 'secret';
const KEY_ID = 'key';

const token = jwt.sign({}, JWT_SECRET, { keyid: KEY_ID });

console.log(token);
