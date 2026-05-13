// config/credentials.js
// Keep credentials outside source control and load from environment variables.

try {
    require('dotenv').config();
} catch (err) {
    // dotenv is optional; in production, use environment variables directly.
}

const { API_KEY, DB_PASSWORD } = process.env;

module.exports = {
    API_KEY,
    DB_PASSWORD,
};
