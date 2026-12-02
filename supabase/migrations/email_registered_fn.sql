create or replace function public.email_registered(p_email text)
returns boolean language sql security definer set search_path = public, auth stable as $$
  select exists (select 1 from auth.users where lower(email) = lower(trim(p_email)));
$$;
grant execute on function public.email_registered(text) to anon, authenticated;