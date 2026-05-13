// SAMPLE JavaScript file with intentional security and quality issues
// Used for demo purposes by the Code Quality Analyzer

// Load credentials from environment variables instead of hardcoding secrets.
const { API_KEY, DB_PASSWORD } = require('../config/credentials');

if (!API_KEY || !DB_PASSWORD) {
    throw new Error('Missing API_KEY or DB_PASSWORD. Set them in .env or environment variables.');
}

// Using var everywhere (should be const/let)
var userCount = 0;
var isLoggedIn = false;

// SECURITY: XSS vulnerability via innerHTML
function displayUserComment(comment) {
    document.getElementById('comments').innerHTML = comment;  // XSS!
}

// SECURITY: Insecure token storage
function saveAuthToken(token) {
    localStorage.setItem('auth_token', token);  // Vulnerable to XSS theft
}

// ERROR: Loose equality comparisons
function checkStatus(status) {
    if (status == null) {  // Should use ===
        return "empty";
    }
    if (status == 0) {  // Coerces "" and false to 0!
        return "zero";
    }
    return "other";
}

// PERFORMANCE: DOM query inside loop
function renderItems(items) {
    for (let i = 0; i < items.length; i++) {
        // Bad: queries DOM every iteration!
        document.getElementById('list').innerHTML += `<li>${items[i]}</li>`;
    }
}

// PERFORMANCE: forEach + push instead of map
function transformData(data) {
    const result = [];
    data.forEach(item => result.push(item.name.toUpperCase()));
    return result;  // Should use: data.map(item => item.name.toUpperCase())
}

// SECURITY: Insecure random for session ID
function generateSessionId() {
    return Math.random().toString(36).substr(2, 9);  // Predictable!
}

// PERFORMANCE: JSON deepclone (very slow)
function cloneConfig(config) {
    return JSON.parse(JSON.stringify(config));  // 50-100x slower than structuredClone
}

// ERROR: eval usage
function evaluateExpression(expr) {
    return eval(expr);  // Severe security risk!
}

// PERFORMANCE: Missing request cancellation
async function fetchData(url) {
    const response = await fetch(url);  // No AbortController, no timeout
    return response.json();
}

// ERROR: Callback hell (should use async/await)
function processUserData(userId) {
    getUser(userId, function(user) {
        getOrders(user.id, function(orders) {
            getInvoices(orders[0].id, function(invoices) {
                // 5 levels of callback nesting!
                processInvoices(invoices, function(result) {
                    displayResult(result);
                });
            });
        });
    });
}

// UNUSED: Dead function
function deprecatedApiCall(endpoint) {
    // This was replaced by fetchData() but never deleted
    var xhr = new XMLHttpRequest();
    xhr.open('GET', endpoint, false);  // Synchronous XHR - blocks UI!
    xhr.send();
    return xhr.responseText;
}

// Memory leak: interval without cleanup
function startPolling() {
    setInterval(() => {
        fetchData('/api/status');  // Runs forever, no cleanup!
    }, 1000);
}

// TODO: Add proper error handling
async function loginUser(username, password) {
    try {
        const response = await fetch('/api/login', {
            method: 'POST',
            body: JSON.stringify({username, password})
        });
        const data = await response.json();
        
        // SECURITY: Storing sensitive data in localStorage
        localStorage.setItem('user_token', data.token);
        localStorage.setItem('user_password', password);  // NEVER store passwords!
        
        return data;
    } catch() {}  // Empty catch - swallows all errors!
}

module.exports = { loginUser, fetchData, generateSessionId };
