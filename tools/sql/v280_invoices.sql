-- V280: customers, invoices (store orders arrive as drafts), payments, maintenance flag
create table if not exists public.pp_customers(
  id uuid primary key default gen_random_uuid(),
  name text not null check (length(name) between 1 and 120),
  phone text default '' check (length(phone)<=40),
  branch text not null default 'LB' check (branch in ('LB','SY')),
  discount numeric not null default 0 check (discount between 0 and 100),
  notes text default '' check (length(notes)<=1000),
  token text not null unique default encode(extensions.gen_random_bytes(16),'hex'),
  created_at timestamptz not null default now());

create table if not exists public.pp_invoices(
  id uuid primary key default gen_random_uuid(),
  number text unique,
  order_no text unique,
  branch text not null default 'LB' check (branch in ('LB','SY')),
  kind text not null default 'invoice' check (kind in ('invoice','quote')),
  status text not null default 'draft' check (status in ('draft','sent','void')),
  source text not null default 'admin' check (source in ('admin','store')),
  customer_id uuid references public.pp_customers(id) on delete set null,
  items jsonb not null default '[]'::jsonb,
  total numeric not null default 0,
  fx jsonb not null default '{"show":false}'::jsonb,
  note text default '' check (length(note)<=2000),
  token text not null unique default encode(extensions.gen_random_bytes(16),'hex'),
  created_at timestamptz not null default now(),
  sent_at timestamptz);
create index if not exists pp_invoices_customer on public.pp_invoices(customer_id, sent_at desc);
create index if not exists pp_invoices_status on public.pp_invoices(status, created_at desc);

create table if not exists public.pp_payments(
  id uuid primary key default gen_random_uuid(),
  customer_id uuid not null references public.pp_customers(id) on delete cascade,
  amount numeric not null check (amount>0),
  paid_on date not null default current_date,
  note text default '' check (length(note)<=500),
  created_at timestamptz not null default now());

create table if not exists public.pp_counters(k text primary key, n int not null default 0);

create table if not exists public.pp_site_flags(
  id int primary key default 1 check (id=1),
  maintenance jsonb not null default '{"on":false}'::jsonb,
  updated_at timestamptz not null default now());
insert into public.pp_site_flags(id) values (1) on conflict do nothing;

alter table public.pp_customers enable row level security;
alter table public.pp_invoices enable row level security;
alter table public.pp_payments enable row level security;
alter table public.pp_counters enable row level security;
alter table public.pp_site_flags enable row level security;

drop policy if exists own_all on public.pp_customers;
create policy own_all on public.pp_customers for all to authenticated using (public.is_admin()) with check (public.is_admin());
drop policy if exists own_all on public.pp_invoices;
create policy own_all on public.pp_invoices for all to authenticated using (public.is_admin()) with check (public.is_admin());
drop policy if exists own_all on public.pp_payments;
create policy own_all on public.pp_payments for all to authenticated using (public.is_admin()) with check (public.is_admin());
drop policy if exists flags_read on public.pp_site_flags;
create policy flags_read on public.pp_site_flags for select to anon, authenticated using (true);
drop policy if exists flags_own on public.pp_site_flags;
create policy flags_own on public.pp_site_flags for update to authenticated using (public.is_admin()) with check (public.is_admin());
revoke all on public.pp_counters from anon, authenticated;

-- next number like LB-2026-0001 / ORD-2026-0001 (owner or definer functions only)
create or replace function public.pp_next_no(p_prefix text) returns text
language plpgsql security definer set search_path=public as $$
declare y text:=to_char(now() at time zone 'Asia/Beirut','YYYY'); k text:=p_prefix||'-'||y; v int;
begin
  insert into pp_counters(k,n) values(k,1) on conflict (k) do update set n=pp_counters.n+1 returning n into v;
  return k||'-'||lpad(v::text,4,'0');
end $$;
revoke all on function public.pp_next_no(text) from public, anon, authenticated;

-- owner: give an invoice its final number and mark it sent
create or replace function public.pp_invoice_send(p_id uuid) returns text
language plpgsql security definer set search_path=public as $$
declare r pp_invoices; n text;
begin
  if not is_admin() then raise exception 'not allowed'; end if;
  select * into r from pp_invoices where id=p_id for update;
  if not found then raise exception 'not found'; end if;
  if r.customer_id is null then raise exception 'choose a customer first'; end if;
  n:=coalesce(r.number, pp_next_no(r.branch));
  update pp_invoices set number=n, status='sent', sent_at=coalesce(sent_at,now()) where id=p_id;
  return n;
end $$;
revoke all on function public.pp_invoice_send(uuid) from public, anon;
grant execute on function public.pp_invoice_send(uuid) to authenticated;

-- customer (anon): send the cart -> a draft for the owner, prices taken from the store, never from the browser
create or replace function public.pp_submit_order(p_branch text, p_lines jsonb, p_note text default '') returns text
language plpgsql security definer set search_path=public as $$
declare it jsonb; pr products; q int; sz text; price numeric; items jsonb:='[]'::jsonb; tot numeric:=0; ono text; nm text; spec text; img text;
begin
  if jsonb_typeof(p_lines)<>'array' or jsonb_array_length(p_lines)=0 or jsonb_array_length(p_lines)>60 then raise exception 'bad lines'; end if;
  if (select count(*) from pp_invoices where source='store' and created_at>now()-interval '10 minutes')>=40 then raise exception 'busy'; end if;
  for it in select * from jsonb_array_elements(p_lines) loop
    select * into pr from products where id=(it->>'id') and active;
    if not found then continue; end if;
    q:=greatest(1,least(100000,coalesce((it->>'qty')::int,1)));
    sz:=nullif(left(coalesce(it->>'size',''),20),'');
    price:=coalesce(case when sz is not null then (pr.extra->'sizePrices'->>sz)::numeric end, pr.price, 0);
    nm:=split_part(coalesce(pr.name_ar,''),' – ',1);
    spec:=nullif(trim(substr(coalesce(pr.name_ar,''),length(nm)+4)),'');
    if sz is not null and spec is not null then spec:=regexp_replace(spec,'\d+(\.\d+)?A\s*-\s*\d+(\.\d+)?A',sz); end if;
    img:=coalesce(pr.images[2],pr.images[1],'');
    items:=items||jsonb_build_object('product_id',pr.id,'code',pr.code,'name',nm,'spec',concat_ws(' · ',spec,nullif(trim(coalesce(pr.brand,'')||' '||coalesce(pr.model,'')),''),pr.code),'size',sz,'img',img,'qty',q,'price',price);
    tot:=tot+q*price;
  end loop;
  if jsonb_array_length(items)=0 then raise exception 'no products'; end if;
  ono:=pp_next_no('ORD');
  insert into pp_invoices(order_no,branch,status,source,items,total,note)
  values(ono, case when p_branch='SY' then 'SY' else 'LB' end,'draft','store',items,round(tot,2),left(coalesce(p_note,''),2000));
  return ono;
end $$;
revoke all on function public.pp_submit_order(text,jsonb,text) from public;
grant execute on function public.pp_submit_order(text,jsonb,text) to anon, authenticated;

-- customer link: one sent invoice by its secret token
create or replace function public.pp_public_invoice(p_token text) returns jsonb
language sql stable security definer set search_path=public as $$
  select jsonb_build_object('number',i.number,'kind',i.kind,'branch',i.branch,'order_no',i.order_no,'items',i.items,'total',i.total,'fx',i.fx,
    'date',to_char(coalesce(i.sent_at,i.created_at) at time zone 'Asia/Beirut','DD/MM/YYYY'),'customer',c.name,'phone',c.phone)
  from pp_invoices i left join pp_customers c on c.id=i.customer_id
  where i.token=p_token and i.status='sent' and length(p_token)=32;
$$;
revoke all on function public.pp_public_invoice(text) from public;
grant execute on function public.pp_public_invoice(text) to anon, authenticated;

-- customer link: account statement (invoices + payments), no discount shown anywhere
create or replace function public.pp_public_statement(p_token text) returns jsonb
language sql stable security definer set search_path=public as $$
  select jsonb_build_object('customer',c.name,'phone',c.phone,'branch',c.branch,
    'rows',coalesce((select jsonb_agg(x order by x->>'sort') from (
       select jsonb_build_object('sort',to_char(i.sent_at,'YYYYMMDDHH24MISS'),'date',to_char(i.sent_at at time zone 'Asia/Beirut','DD/MM/YYYY'),'what',i.number,'debit',i.total,'credit',0) x
         from pp_invoices i where i.customer_id=c.id and i.status='sent' and i.kind='invoice'
       union all
       select jsonb_build_object('sort',to_char(p.created_at,'YYYYMMDDHH24MISS'),'date',to_char(p.paid_on,'DD/MM/YYYY'),'what','payment','debit',0,'credit',p.amount)
         from pp_payments p where p.customer_id=c.id) s),'[]'::jsonb))
  from pp_customers c where c.token=p_token and length(p_token)=32;
$$;
revoke all on function public.pp_public_statement(text) from public;
grant execute on function public.pp_public_statement(text) to anon, authenticated;

-- fix: unambiguous counter key
create or replace function public.pp_next_no(p_prefix text) returns text
language plpgsql security definer set search_path=public as $$
declare v_key text:=p_prefix||'-'||to_char(now() at time zone 'Asia/Beirut','YYYY'); v int;
begin
  insert into pp_counters as c(k,n) values(v_key,1) on conflict (k) do update set n=c.n+1 returning c.n into v;
  return v_key||'-'||lpad(v::text,4,'0');
end $$;
revoke all on function public.pp_next_no(text) from public, anon, authenticated;

-- grants (RLS still decides: owner only)
revoke all on public.pp_customers, public.pp_invoices, public.pp_payments, public.pp_site_flags, public.pp_counters from anon, authenticated;
grant select, insert, update, delete on public.pp_customers, public.pp_invoices, public.pp_payments to authenticated;
grant select on public.pp_site_flags to anon, authenticated;
grant update on public.pp_site_flags to authenticated;
