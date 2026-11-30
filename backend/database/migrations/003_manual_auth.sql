alter table users add column password_hash text;
alter table users add column role text default 'user';
alter table users add column provider text default 'password';
