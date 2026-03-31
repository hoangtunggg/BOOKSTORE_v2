-- Create databases for MySQL services
CREATE DATABASE IF NOT EXISTS customer_db;
CREATE DATABASE IF NOT EXISTS staff_db;

-- Grant privileges
GRANT ALL PRIVILEGES ON customer_db.* TO 'tunglh_user'@'%';
GRANT ALL PRIVILEGES ON staff_db.* TO 'tunglh_user'@'%';
FLUSH PRIVILEGES;
