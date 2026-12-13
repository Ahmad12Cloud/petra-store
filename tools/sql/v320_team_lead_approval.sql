-- V320: team-leader approval (role 'lead'; employee perms.lead = leader email)
alter table pp_invoices add column if not exists appr text;            -- null | pending | ok | back
alter table pp_invoices add column if not exists appr_by text;
alter table pp_invoices add column if not exists appr_note text;
alter table pp_invoices add column if not exists appr_at timestamptz;
alter table pp_invoices add column if not exists appr_seen_at timestamptz;

create or replace function pp_q_lead_of(p_email text) returns text language sql stable security definer set search_path to 'public' as $$
  select s.perms->>'lead' from app_staff s
   where s.email=lower(p_email) and s.active and coalesce(s.perms->>'lead','')<>''
     and exists(select 1 from app_staff l where l.email=s.perms->>'lead' and l.active and coalesce(l.perms->>'role','')='lead')
$$;
create or replace function pp_is_my_team(p_email text) returns boolean language sql stable security definer set search_path to 'public' as $$
  select pp_q_role()='lead' and coalesce(pp_q_lead_of(p_email),'')=pp_me()
$$;
create or replace function pp_my_lead() returns table(email text, name text) language sql stable security definer set search_path to 'public' as $$
  select l.email, l.name from app_staff l where l.email=pp_q_lead_of(pp_me())
$$;
grant execute on function pp_q_lead_of(text), pp_is_my_team(text), pp_my_lead() to authenticated;

drop policy if exists staff_q_sel on pp_invoices;
create policy staff_q_sel on pp_invoices for select using (pp_q_perm('quotes') and (created_by=pp_me() or pp_q_perm('quotes_all') or pp_q_sup() or pp_is_my_team(created_by)));
drop policy if exists staff_q_upd on pp_invoices;
create policy staff_q_upd on pp_invoices for update using (pp_q_perm('quotes') and (created_by=pp_me() or pp_q_sup() or pp_is_my_team(created_by)))
  with check (kind='quote' and (created_by=pp_me() or pp_q_sup() or pp_is_my_team(created_by)));
drop policy if exists staff_c_sel on pp_customers;
create policy staff_c_sel on pp_customers for select using (pp_q_perm('quotes') and (pp_q_perm('quotes_all') or pp_q_sup() or created_by=pp_me()
  or exists(select 1 from pp_invoices i where i.customer_id=pp_customers.id and (i.created_by=pp_me() or pp_is_my_team(i.created_by)))));

create or replace function pp_inv_appr() returns trigger language plpgsql security definer set search_path to 'public' as $$
declare boss boolean := is_admin() or pp_q_sup() or pp_is_my_team(new.created_by);
begin
  if tg_op='INSERT' then
    if new.appr in ('ok','back') and not boss then raise exception 'not allowed'; end if;
    return new;
  end if;
  if new.appr is distinct from old.appr and new.appr in ('ok','back') and not boss then raise exception 'not allowed'; end if;
  if not boss and pp_me()=new.created_by and pp_q_lead_of(new.created_by) is not null and coalesce(old.appr,'') in ('ok','pending')
     and new.appr is not distinct from old.appr
     and (new.items is distinct from old.items or new.adj is distinct from old.adj or new.notes is distinct from old.notes
          or new.customer_id is distinct from old.customer_id or new.total is distinct from old.total) then
    new.appr:=null;
  end if;
  return new;
end $$;
drop trigger if exists pp_inv_appr on pp_invoices;
create trigger pp_inv_appr before insert or update on pp_invoices for each row execute function pp_inv_appr();

create or replace function public.pp_invoice_send(p_id uuid) returns text language plpgsql security definer set search_path to 'public' as $function$
declare r pp_invoices; n text; w jsonb;
begin
  select * into r from pp_invoices where id=p_id for update;
  if not found then raise exception 'not found'; end if;
  if not (is_admin() or (pp_q_perm('quotes') and (r.created_by=pp_me() or pp_q_sup()))) then raise exception 'not allowed'; end if;
  if not is_admin() and not pp_q_sup() and pp_q_lead_of(r.created_by) is not null and coalesce(r.appr,'')<>'ok' then raise exception 'needs_approval'; end if;
  if r.customer_id is null then raise exception 'choose a customer first'; end if;
  n:=coalesce(r.number, pp_next_no('PPE'));
  if r.prepared_by is null then w:=pp_who(); end if;
  update pp_invoices set number=n, status='sent', sent_at=coalesce(sent_at,now()), trashed_at=null, trashed_by=null,
    prepared_by=coalesce(prepared_by,w->>'by'), prepared_role=coalesce(prepared_role,w->>'role') where id=p_id;
  return n;
end $function$;

create or replace function pp_splash() returns jsonb language sql stable security definer set search_path to 'public' as $$ select v from pp_kv where k='q_splash' $$;
grant execute on function pp_splash() to anon, authenticated;
