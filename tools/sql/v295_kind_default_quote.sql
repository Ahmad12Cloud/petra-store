-- V295 (APPLIED 11 Dec 2026): store documents are quotations only.
alter table pp_invoices alter column kind set default 'quote';
update pp_invoices set kind='quote' where status='draft' and kind='invoice';
