DELETE FROM classes;

INSERT INTO classes (name, value) VALUES ('Huone', 'Eko');
INSERT INTO classes (name, value) VALUES ('Huone', 'Tavallinen');
INSERT INTO classes (name, value) VALUES ('Huone', 'Vippi');

INSERT OR IGNORE INTO users (username, password_hash)
VALUES (
    'testi',
    'scrypt:32768:8:1$NhA1ubvijmg1AddH$10811feb31515c3bcde53028bb5ddcf5d9b4b0bd22aa5a418250ccf3992d2b127142100598199629f534c72f774773a7efff49086601804e97fdf74c1564bd9a'
);
