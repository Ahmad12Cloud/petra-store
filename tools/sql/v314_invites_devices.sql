-- V314: staff invite links (employee picks own password), device binding, link-based password reset
create table if not exists pp_invites(
  token_hash text primary key,
  email text not null,
  name text,
  kind text not null default 'invite',      -- invite | reset
  created_at timestamptz not null default now(),
  expires_at timestamptz not null default now()+interval '48 hours',
  used_at timestamptz);
alter table pp_invites enable row level security;
drop policy if exists pp_invites_admin on pp_invites;
create policy pp_invites_admin on pp_invites for all using (is_admin()) with check (is_admin());

create table if not exists pp_devices(
  id bigserial primary key,
  email text not null,
  device text not null,
  ua text,
  status text not null default 'pending',  -- ok | pending | blocked
  created_at timestamptz not null default now(),
  decided_at timestamptz,
  unique(email,device));
alter table pp_devices enable row level security;
drop policy if exists pp_devices_admin on pp_devices;
create policy pp_devices_admin on pp_devices for all using (is_admin()) with check (is_admin());

-- called by the quotes app after a staff login. First device is accepted; for 48h after an
-- invite/reset is claimed a 2nd device is accepted too (iPhone home-screen app has its own storage).
create or replace function pp_device_check(p_dev text, p_ua text) returns text
language plpgsql security definer set search_path to 'public' as $$
declare e text:=lower(coalesce(auth.jwt()->>'email','')); s text; nok int; claimed timestamptz;
begin
  if is_admin() then return 'ok'; end if;
  if not exists(select 1 from app_staff where email=e and active) then return 'blocked'; end if;
  if coalesce(p_dev,'')='' then return 'pending'; end if;
  select status into s from pp_devices where email=e and device=p_dev;
  if found then return s; end if;
  select count(*) into nok from pp_devices where email=e and status='ok';
  select max(used_at) into claimed from pp_invites where email=e and used_at is not null;
  if nok=0 or (nok<2 and claimed>now()-interval '48 hours') then
    insert into pp_devices(email,device,ua,status,decided_at) values(e,p_dev,left(p_ua,200),'ok',now());
    return 'ok';
  end if;
  insert into pp_devices(email,device,ua,status) values(e,p_dev,left(p_ua,200),'pending') on conflict do nothing;
  return 'pending';
end $$;
grant execute on function pp_device_check(text,text) to authenticated;

grant all on pp_invites, pp_devices to service_role;
grant select, insert, update, delete on pp_invites, pp_devices to authenticated;
grant usage, select on sequence pp_devices_id_seq to service_role, authenticated;
