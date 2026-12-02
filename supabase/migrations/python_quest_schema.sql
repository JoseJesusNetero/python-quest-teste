create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  username text not null default 'Pequeno Programador',
  xp integer not null default 0,
  stars integer not null default 0,
  level integer not null default 1,
  created_at timestamptz not null default now()
);
alter table public.profiles enable row level security;
drop policy if exists "own profile select" on public.profiles;
create policy "own profile select" on public.profiles for select using (auth.uid() = id);
drop policy if exists "own profile update" on public.profiles;
create policy "own profile update" on public.profiles for update using (auth.uid() = id);

create or replace function public.handle_new_user() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  insert into public.profiles (id, username)
  values (new.id, coalesce(nullif(new.raw_user_meta_data->>'username',''), split_part(new.email,'@',1)))
  on conflict (id) do nothing;
  return new;
end $$;
drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users
  for each row execute function public.handle_new_user();

create or replace function public.add_xp(amount integer)
returns public.profiles language plpgsql security definer set search_path = public as $$
declare p public.profiles;
begin
  update public.profiles
     set xp = xp + amount,
         stars = stars + 1,
         level = ((xp + amount) / 500) + 1
   where id = auth.uid()
   returning * into p;
  return p;
end $$;
grant execute on function public.add_xp(integer) to authenticated;

create or replace function public.check_email(p_email text)
returns text language sql security definer set search_path = public, auth stable as $$
  select case
    when not exists (select 1 from auth.users where lower(email) = lower(trim(p_email))) then 'not_found'
    when exists (select 1 from auth.users where lower(email) = lower(trim(p_email)) and email_confirmed_at is null) then 'unconfirmed'
    else 'confirmed' end;
$$;
grant execute on function public.check_email(text) to anon, authenticated;