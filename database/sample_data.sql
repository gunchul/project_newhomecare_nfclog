-- Sample data for testing

USE homecare_nfc;

-- Insert sample workers
INSERT INTO workers (name) VALUES
('John Smith'),
('Sarah Johnson'),
('Michael Brown');

-- Insert worker phone numbers
INSERT INTO worker_phones (worker_id, phone_number, is_primary) VALUES
(1, '0412345678', TRUE),
(1, '0498765432', FALSE),
(2, '0423456789', TRUE),
(3, '0434567890', TRUE),
(3, '0487654321', FALSE);

-- Insert sample clients
INSERT INTO clients (client_id, name, address, contact_phone, latitude, longitude) VALUES
('CLT001', 'Alice Williams', '123 Main St, Sydney NSW 2000', '0411222333', -33.8688, 151.2093),
('CLT002', 'Bob Davis', '456 George St, Melbourne VIC 3000', '0422333444', -37.8136, 144.9631),
('CLT003', 'Carol Martinez', '789 Queen St, Brisbane QLD 4000', '0433444555', -27.4698, 153.0251);

-- Insert sample NFC tags (with dummy AES keys - replace with real ones)
INSERT INTO nfc_tags (tag_uid, client_id, picc_data, aes_key, is_active) VALUES
('04E1F2A3B4C5D6', 1, NULL, 'DEADBEEFDEADBEEFDEADBEEFDEADBEEF', TRUE),
('04A5B6C7D8E9F0', 2, NULL, 'CAFEBABECAFEBABECAFEBABECAFEBABE', TRUE),
('0412345678ABCD', 3, NULL, '0123456789ABCDEF0123456789ABCDEF', TRUE);

-- Insert sample visits
INSERT INTO visits (worker_id, phone_number, client_id, tag_uid, visited_at, latitude, longitude, user_agent, cmac_verified) VALUES
(1, '0412345678', 1, '04E1F2A3B4C5D6', '2026-02-05 08:30:00', -33.8688, 151.2093, 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X)', TRUE),
(2, '0423456789', 2, '04A5B6C7D8E9F0', '2026-02-05 09:15:00', -37.8136, 144.9631, 'Mozilla/5.0 (Linux; Android 13)', TRUE),
(3, '0434567890', 3, '0412345678ABCD', '2026-02-05 10:00:00', -27.4698, 153.0251, 'Mozilla/5.0 (iPhone; CPU iPhone OS 15_0 like Mac OS X)', TRUE);
