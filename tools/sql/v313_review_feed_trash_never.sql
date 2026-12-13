-- V313: staff-activity review feed + trash "never" + customer trash timing
alter table pp_invoices add column if not exists reviewed_at timestamptz;
alter table pp_invoices add column if not exists edited_at timestamptz;
update pp_invoices set reviewed_at=now() where reviewed_at is null and status in ('sent','trash');

create or replace function pp_inv_edited() returns trigger language plpgsql as $$
begin
  if old.status='sent' and new.status='sent' and (new.items is distinct from old.items or new.adj is distinct from old.adj
     or new.notes is distinct from old.notes or new.customer_id is distinct from old.customer_id or new.total is distinct from old.total) then
    new.edited_at:=now();
  end if;
  return new;
end $$;
drop trigger if exists pp_inv_edited on pp_invoices;
create trigger pp_inv_edited before update on pp_invoices for each row execute function pp_inv_edited();

-- 0 (or missing) = never auto-delete
create or replace function public.pp_trash_purge() returns integer language plpgsql security definer set search_path to 'public' as $function$
declare d int; n int;
begin
  if not is_admin() then return 0; end if;
  select (v#>>'{}')::int into d from pp_kv where k='trash_days';
  if coalesce(d,0)<=0 then return 0; end if;
  delete from pp_invoices where status='trash' and trashed_at < now() - make_interval(days=>d);
  get diagnostics n = row_count;
  delete from pp_customers c where c.deleted_at < now() - make_interval(days=>d)
    and not exists(select 1 from pp_invoices i where i.customer_id=c.id);
  return n;
end $function$;

insert into pp_kv(k,v) values('trash_days','0'::jsonb) on conflict (k) do update set v='0'::jsonb;
