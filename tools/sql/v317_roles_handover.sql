-- V317: quote roles (rep / sup / full), hand-over to employee, who deleted
alter table pp_invoices add column if not exists trashed_by text;
alter table pp_invoices add column if not exists ready_at timestamptz;
alter table pp_invoices add column if not exists ready_by text;
alter table pp_invoices add column if not exists ready_note text;
alter table pp_invoices add column if not exists ready_seen_at timestamptz;

create or replace function pp_q_role() returns text language sql stable security definer set search_path to 'public' as $$
  select coalesce((select coalesce(perms->>'role','rep') from app_staff where email=lower(coalesce(auth.jwt()->>'email','')) and active and coalesce((perms->>'quotes')::boolean,false)),'')
$$;
create or replace function pp_q_sup() returns boolean language sql stable security definer set search_path to 'public' as $$ select pp_q_role() in ('sup','full') $$;
create or replace function pp_q_full() returns boolean language sql stable security definer set search_path to 'public' as $$ select pp_q_role()='full' $$;
grant execute on function pp_q_role(), pp_q_sup(), pp_q_full() to authenticated;

-- invoices
drop policy if exists staff_q_sel on pp_invoices;
create policy staff_q_sel on pp_invoices for select using (pp_q_perm('quotes') and (created_by=pp_me() or pp_q_perm('quotes_all') or pp_q_sup()));
drop policy if exists staff_q_ins on pp_invoices;
create or replace function pp_is_quote_staff(p_email text) returns boolean language sql stable security definer set search_path to 'public' as $$
  select exists(select 1 from app_staff s where s.email=lower(p_email) and s.active and coalesce((s.perms->>'quotes')::boolean,false))
$$;
grant execute on function pp_is_quote_staff(text) to authenticated;
create policy staff_q_ins on pp_invoices for insert with check (pp_q_perm('quotes') and kind='quote' and (created_by=pp_me() or (pp_q_sup() and pp_is_quote_staff(created_by))));
drop policy if exists staff_q_upd on pp_invoices;
create policy staff_q_upd on pp_invoices for update using (pp_q_perm('quotes') and (created_by=pp_me() or pp_q_sup()))
  with check (kind='quote' and (created_by=pp_me() or pp_q_sup()));
drop policy if exists staff_q_del on pp_invoices;
create policy staff_q_del on pp_invoices for delete using (pp_q_full());

-- customers
drop policy if exists staff_c_sel on pp_customers;
create policy staff_c_sel on pp_customers for select using (pp_q_perm('quotes') and (pp_q_perm('quotes_all') or pp_q_sup() or created_by=pp_me()
  or exists(select 1 from pp_invoices i where i.customer_id=pp_customers.id and i.created_by=pp_me())));
drop policy if exists staff_c_upd on pp_customers;
create policy staff_c_upd on pp_customers for update using (pp_q_perm('quotes') and (created_by=pp_me() or pp_q_sup()))
  with check (created_by=pp_me() or pp_q_sup());

-- team (full): read quote staff + devices, decide/remove devices; pause via rpc
drop policy if exists app_staff_qfull_sel on app_staff;
create policy app_staff_qfull_sel on app_staff for select using (pp_q_full() and coalesce((perms->>'quotes')::boolean,false));
drop policy if exists pp_devices_qfull on pp_devices;
create policy pp_devices_qfull on pp_devices for all using (pp_q_full()) with check (pp_q_full());

create or replace function pp_staff_set_active(p_email text, p_active boolean) returns boolean
language plpgsql security definer set search_path to 'public' as $$
begin
  if not (is_admin() or pp_q_full()) then raise exception 'not allowed'; end if;
  update app_staff set active=p_active where email=lower(p_email) and coalesce((perms->>'quotes')::boolean,false)
    and (is_admin() or coalesce(perms->>'role','rep')<>'full');
  return found;
end $$;
grant execute on function pp_staff_set_active(text,boolean) to authenticated;

-- names for «اكتب باسم»
create or replace function pp_quote_staff() returns table(email text, name text, eng boolean, role text)
language sql stable security definer set search_path to 'public' as $$
  select s.email, s.name, coalesce((s.perms->>'eng')::boolean,false), coalesce(s.perms->>'role','rep')
  from app_staff s where s.active and coalesce((s.perms->>'quotes')::boolean,false) and (is_admin() or pp_q_sup()) order by s.name
$$;
grant execute on function pp_quote_staff() to authenticated;

-- a supervisor may also send (e.g. his own quotes); prepared_by stays the writer's
create or replace function public.pp_invoice_send(p_id uuid) returns text language plpgsql security definer set search_path to 'public' as $function$
declare r pp_invoices; n text; w jsonb;
begin
  select * into r from pp_invoices where id=p_id for update;
  if not found then raise exception 'not found'; end if;
  if not (is_admin() or (pp_q_perm('quotes') and (r.created_by=pp_me() or pp_q_sup()))) then raise exception 'not allowed'; end if;
  if r.customer_id is null then raise exception 'choose a customer first'; end if;
  n:=coalesce(r.number, pp_next_no('PPE'));
  if r.prepared_by is null then w:=pp_who(); end if;
  update pp_invoices set number=n, status='sent', sent_at=coalesce(sent_at,now()), trashed_at=null, trashed_by=null,
    prepared_by=coalesce(prepared_by,w->>'by'), prepared_role=coalesce(prepared_role,w->>'role') where id=p_id;
  return n;
end $function$;
