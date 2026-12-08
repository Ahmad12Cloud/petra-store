-- V281: customer details in the cart -> the store order is issued as an invoice (number = ORD-…) visible to the customer by its link
alter table pp_customers add column if not exists company text not null default '';
alter table pp_customers add column if not exists offers boolean not null default false;
alter table pp_customers add column if not exists offers_at timestamptz;
alter table pp_customers add column if not exists source text not null default 'admin';

create or replace function public.pp_place_order(p_branch text, p_lines jsonb, p_note text, p_name text, p_company text, p_phone text, p_offers boolean)
returns jsonb language plpgsql security definer set search_path=public as $$
declare it jsonb; pr products; q int; sz text; price numeric; items jsonb:='[]'::jsonb; tot numeric:=0; ono text; nm text; spec text; img text;
        v_digits text:=regexp_replace(coalesce(p_phone,''),'\D','','g'); v_name text:=left(trim(coalesce(p_name,'')),80); v_co text:=left(trim(coalesce(p_company,'')),100);
        v_br text:=case when p_branch='SY' then 'SY' else 'LB' end; cid uuid; tok text;
begin
  if length(v_name)<2 then raise exception 'name required'; end if;
  if length(v_digits)<8 or length(v_digits)>15 then raise exception 'phone required'; end if;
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
  -- same phone = same customer (the owner's name/discount are never overwritten)
  select id into cid from pp_customers where regexp_replace(coalesce(phone,''),'\D','','g')=v_digits order by created_at limit 1;
  if cid is null then
    insert into pp_customers(name,company,phone,branch,source,offers,offers_at)
    values(v_name,v_co,'+'||v_digits,v_br,'store',coalesce(p_offers,false),case when p_offers then now() end) returning id into cid;
  else
    update pp_customers set company=case when company='' then v_co else company end,
      offers=offers or coalesce(p_offers,false), offers_at=case when p_offers and not offers then now() else offers_at end where id=cid;
  end if;
  ono:=pp_next_no('ORD');
  insert into pp_invoices(order_no,branch,status,source,customer_id,items,total,note)
  values(ono,v_br,'draft','store',cid,items,round(tot,2),left(coalesce(p_note,''),2000)) returning token into tok;
  return jsonb_build_object('no',ono,'token',tok,'total',round(tot,2));
end $$;
revoke all on function public.pp_place_order(text,jsonb,text,text,text,text,boolean) from public;
grant execute on function public.pp_place_order(text,jsonb,text,text,text,text,boolean) to anon, authenticated;

-- the customer can open his store-order invoice right away (Ref = ORD-… until the owner approves it and gives LB-/SY- number)
create or replace function public.pp_public_invoice(p_token text) returns jsonb
language sql stable security definer set search_path=public as $$
  select jsonb_build_object('number',coalesce(i.number,i.order_no),'kind',i.kind,'branch',i.branch,'order_no',i.order_no,'items',i.items,'total',i.total,'fx',i.fx,
    'date',to_char(coalesce(i.sent_at,i.created_at) at time zone 'Asia/Beirut','DD/MM/YYYY'),
    'customer',coalesce(nullif(c.company,''),c.name),'contact',case when coalesce(c.company,'')<>'' then c.name end,'phone',c.phone)
  from pp_invoices i left join pp_customers c on c.id=i.customer_id
  where i.token=p_token and length(p_token)=32 and (i.status='sent' or (i.status='draft' and i.source='store'));
$$;
revoke all on function public.pp_public_invoice(text) from public;
grant execute on function public.pp_public_invoice(text) to anon, authenticated;
