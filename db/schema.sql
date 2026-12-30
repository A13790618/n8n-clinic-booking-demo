CREATE TABLE IF NOT EXISTS slots (slot_time DATETIME PRIMARY KEY);
CREATE TABLE IF NOT EXISTS bookings (
  slot_time DATETIME PRIMARY KEY,            -- one booking per slot, enforced by the database
  lead_id VARCHAR(40) NOT NULL, name VARCHAR(80) NOT NULL, contact VARCHAR(120) NOT NULL,
  FOREIGN KEY (slot_time) REFERENCES slots(slot_time));
CREATE TABLE IF NOT EXISTS leads (
  lead_id VARCHAR(40) PRIMARY KEY, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  name VARCHAR(80), contact VARCHAR(120), message TEXT, wanted DATETIME, status VARCHAR(20),
  urgency VARCHAR(10), summary VARCHAR(300), read_by VARCHAR(10), customer_reply TEXT, owner_alert TEXT);
