alter table pp_invites add column if not exists attempts int not null default 0;
alter table pp_invites add column if not exists claim_ua text;
alter table pp_invites add column if not exists seen_at timestamptz;
