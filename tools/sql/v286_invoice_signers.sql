-- V286: who signs the invoice (chosen per invoice by the owner): ahmad | ibrahim | both. Existing invoices keep 'ahmad'.
alter table public.pp_invoices add column if not exists sign text not null default 'ahmad' check (sign in ('ahmad','ibrahim','both'));
-- pp_public_invoice now also returns 'sign' (see migration v286_invoice_signers)
