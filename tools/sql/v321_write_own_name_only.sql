-- V321: every signed-in writer creates quotes only in his own name (no "write as")
create or replace function public.pp_inv_stamp() returns trigger language plpgsql security definer set search_path to 'public' as $f$
declare w jsonb;
begin
  if pp_me()<>'' then
    new.created_by:=pp_me();
    w:=pp_who(); if w is not null then new.prepared_by:=w->>'by'; new.prepared_role:=w->>'role'; end if;
  else
    if new.prepared_by is null then w:=pp_who(); if w is not null then new.prepared_by:=w->>'by'; new.prepared_role:=w->>'role'; end if; end if;
  end if;
  return new;
end $f$;
drop policy if exists staff_q_ins on public.pp_invoices;
create policy staff_q_ins on public.pp_invoices for insert with check (pp_q_perm('quotes') and kind='quote' and created_by=pp_me());
