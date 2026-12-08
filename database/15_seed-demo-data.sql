CREATE OR REPLACE FUNCTION public.seed_demo_data(new_user_id integer)
RETURNS void AS $$
BEGIN
    INSERT INTO public.transactions (user_id, counterparty_id, category, amount, occurred_at)
    SELECT new_user_id, counterparty_id, category, amount, occurred_at
    FROM public.transactions WHERE user_id = 2;

    INSERT INTO public.recurring_bills (user_id, counterparty_id, category, amount, due_day)
    SELECT new_user_id, counterparty_id, category, amount, due_day
    FROM public.recurring_bills WHERE user_id = 2;

    UPDATE public.users
    SET balance = (SELECT balance FROM public.users WHERE user_id = 2)
    WHERE user_id = new_user_id;
END;
$$ LANGUAGE plpgsql;