-- Run these statements in the Turso console in order.
-- Adds blob storage columns to datasets so raw and cleaned files live in Turso instead of S3.

ALTER TABLE datasets ADD COLUMN raw_blob BLOB;
ALTER TABLE datasets ADD COLUMN cleaned_blob BLOB;
