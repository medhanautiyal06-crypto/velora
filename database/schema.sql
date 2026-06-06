-- Users Table
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('student', 'admin'))
);

-- Issues Table
CREATE TABLE IF NOT EXISTS issues (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL,
    priority TEXT NOT NULL CHECK(priority IN ('High', 'Medium', 'Low')),
    location TEXT NOT NULL,
    image TEXT,
    status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'Assigned', 'In Progress', 'Resolved')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id)
);

-- Feedback Table
CREATE TABLE IF NOT EXISTS feedback (
    feedback_id INTEGER PRIMARY KEY AUTOINCREMENT,
    issue_id INTEGER NOT NULL,
    rating INTEGER NOT NULL CHECK(rating >= 1 AND rating <= 5),
    comments TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (issue_id) REFERENCES issues (id)
);

-- Insert a default admin account
-- Password is 'admin123' (hashed using werkzeug.security default pbkdf2:sha256)
INSERT INTO users (name, email, password, role) 
SELECT 'Admin User', 'admin@campus.edu', 'scrypt:32768:8:1$yXG573lHWevGz3Q1$a104fcc74dfbd52de1d668fc7fc88a1005a3038fb2d8e4113e3db834220b38779b5c379a94cf4ba7ab1a0f9de2723c52a0a25dcba5856eb28f090b8fc5ce6be1', 'admin'
WHERE NOT EXISTS (SELECT 1 FROM users WHERE email = 'admin@campus.edu');
