-- users becomes "accounts that can log in": drop the seed leftovers,
-- add a password hash, keep user 2 because it owns the demo ledger.

ALTER TABLE public.users DROP COLUMN IF EXISTS avatar_url;

ALTER TABLE public.users ADD COLUMN IF NOT EXISTS password_hash text;

-- CASCADE: also deletes any transactions/budgets/pots/bills these users own
DELETE FROM public.users WHERE user_id <> 2;