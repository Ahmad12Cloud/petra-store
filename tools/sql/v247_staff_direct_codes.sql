-- V247 (pending — run once in Supabase → SQL Editor): staff-added products must not reuse a deleted store code.
-- Adds the codes kept in store_settings.data.pp247Gone to the «highest code + 1» calculation of staff_direct().
-- Safe: changes no product; only rewrites that one line of the function.
do $$
declare d text; o text := $o$from (select coalesce(nullif(extra->>'productCode',''),code) c from products) t$o$;
  n text := $n$from (select coalesce(nullif(extra->>'productCode',''),code) c from products
          union all select jsonb_object_keys(data->'pp247Gone') from store_settings where id=1 and jsonb_typeof(data->'pp247Gone')='object') t /* V247 */$n$;
begin
  select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace s on s.oid=p.pronamespace where s.nspname='public' and p.proname='staff_direct';
  if position(o in d)=0 then raise exception 'V247: anchor not found'; end if;
  execute replace(d,o,n);
end $$;
