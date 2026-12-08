-- V285: per-invoice discount + optional TVA (owner decides on each invoice; nothing stored on the customer)
-- adj = {"dt":"pct"|"amt","dv":number,"vat":number}; pp_invoices.total stays the FINAL total (after discount + TVA)
alter table public.pp_invoices add column if not exists adj jsonb not null default '{}'::jsonb;

create or replace function public.pp_public_invoice(p_token text) returns jsonb
language sql stable security definer set search_path to 'public' as $$
  select jsonb_build_object('number',i.number,'kind',i.kind,'branch',i.branch,'order_no',i.order_no,'items',i.items,'total',i.total,'fx',i.fx,'adj',i.adj,
    'date',to_char(coalesce(i.sent_at,i.created_at) at time zone 'Asia/Beirut','DD/MM/YYYY'),
    'customer',coalesce(nullif(c.company,''),c.name),'contact',case when coalesce(c.company,'')<>'' then c.name end,'phone',c.phone)
  from pp_invoices i left join pp_customers c on c.id=i.customer_id
  where i.status='sent' and ((length(p_token)=32 and i.token=p_token) or (length(p_token)=6 and i.code=upper(p_token)));
$$;
