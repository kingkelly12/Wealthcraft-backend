-- The wealth label on profiles, the leaderboard, search and chat now uses the same names as the rest of the app
-- (Adulting/lib/wealthLevels.ts). The last migration gave it different ones, so a player worth $60,000 was
-- "Index Fund Enjoyer" in one place and "Comfortable" in another.
-- Run this after 20270112000000_net_worth_and_wealth_level.sql, which keeps the label in step with net worth.
-- Safe to run more than once. To change the levels later, change them here (not in the older file) and in the app.

begin;

create or replace function public.wealth_level_for(p_net_worth numeric)
 returns text
 language sql
 immutable
 set search_path to ''
as $function$
  select case
    when p_net_worth >= 10000000000 then 'Generational Wealth'
    when p_net_worth >= 1000000000 then 'Billionaire'
    when p_net_worth >= 100000000 then 'Centimillionaire'
    when p_net_worth >= 10000000 then 'Multi-millionaire'
    when p_net_worth >= 1000000 then 'Millionaire'
    when p_net_worth >= 500000 then 'Halfway to a Million'
    when p_net_worth >= 250000 then 'Quarter-Millionaire'
    when p_net_worth >= 100000 then 'Six-Figure Saver'
    when p_net_worth >= 50000 then 'Index Fund Enjoyer'
    when p_net_worth >= 15000 then 'Getting Comfortable'
    when p_net_worth >= 5000 then 'Emergency Fund Haver'
    when p_net_worth >= 1000 then 'Paycheck to Paycheck'
    when p_net_worth >= 0 then 'Broke Intern'
    when p_net_worth >= -25000 then 'In the Red'
    when p_net_worth is null then 'Broke Intern'
    else 'Drowning'
  end;
$function$;
revoke execute on function public.wealth_level_for(numeric) from public, anon, authenticated;

update public.profiles
   set wealth_level = public.wealth_level_for(net_worth)
 where wealth_level is distinct from public.wealth_level_for(net_worth);

commit;
